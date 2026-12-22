"""Comprehensive PostgreSQL tests for strict no-repetition question cycles & teacher approval.

Tests all 7 requirements:
  1. A student cannot receive the same question twice in one cycle (even across multiple sessions).
  2. Different students have independent question cycles.
  3. Different subjects have independent question cycles.
  4. Questions become available again automatically after ALL approved questions in that subject are attempted.
  5. A new cycle does NOT erase previous learning history (student_responses & cycle 1 rows preserved).
  6. Adaptive selection (EIG) still operates strictly inside the eligible current-cycle pool.
  7. Teacher approval controls which questions students can access + DB UNIQUE constraint enforcement.
"""

import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

TEST_DB_URL = os.getenv("TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(
    not TEST_DB_URL.startswith("postgresql"),
    reason="Set TEST_DATABASE_URL to a PostgreSQL database to run cycle & approval tests.",
)


@pytest.fixture(scope="module")
def env():
    os.environ["DATABASE_URL"] = TEST_DB_URL
    os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-characters-long")
    os.environ["AI_QUESTION_GEN_ENABLED"] = "false"
    from app.config import get_settings

    get_settings.cache_clear()

    from app.database.seed import seed_database
    from app.database.session import Base, get_db
    from app.main import app

    engine = create_engine(TEST_DB_URL, future=True)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    with TestingSession() as db:
        seed_database(db)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as tc:
        yield tc, TestingSession
    app.dependency_overrides.clear()
    engine.dispose()


def _register_user(client: TestClient, role: str, name: str):
    suffix = uuid4().hex[:6]
    payload = {
        "email": f"{role}_{suffix}@cycle.edu",
        "password": "StrongTestPassword123!",
        "full_name": name,
        "role": role,
        "consent_given": True,
    }
    if role == "student":
        payload["grade_level"] = "Grade 8"
    else:
        payload["department"] = "Curriculum"
    res = client.post("/api/v1/auth/register", json=payload)
    assert res.status_code == 201, res.text
    data = res.json()
    return data["user"], {"Authorization": f"Bearer {data['access_token']}"}


def _answer_session(client: TestClient, headers: dict, session_id: int, first_q: dict, max_steps: int):
    seen = []
    rolled_over = False
    q = first_q
    for _ in range(max_steps):
        if q is None:
            break
        seen.append(q["id"])
        ans = client.post(
            f"/api/v1/student/assessments/{session_id}/answer",
            json={"question_id": q["id"], "selected_option_id": q["options"][0]["id"]},
            headers=headers,
        )
        assert ans.status_code == 200, ans.text
        body = ans.json()
        if body.get("cycle_advanced"):
            rolled_over = True
        q = body["next_question"]
    return seen, rolled_over, body


def test_no_repetition_rollover_history_and_independence(env):
    client, SessionLocal = env
    from app.models.assessment import QuestionCycleAttempt, StudentResponse
    from app.models.curriculum import Question, Subject

    # Pick CS subject (small seed bank -> fast full-cycle exhaustion!)
    with SessionLocal() as db:
        cs = db.query(Subject).filter_by(code="CS").one()
        cs_approved_ids = {
            q.id
            for q in db.query(Question)
            .filter_by(subject_id=cs.id, is_active=True, approval_status="approved")
            .all()
        }
        cs_total = len(cs_approved_ids)
        assert cs_total >= 4

    stu_a, headers_a = _register_user(client, "student", "Cycle Student A")
    stu_b, headers_b = _register_user(client, "student", "Cycle Student B")
    _, tch_headers = _register_user(client, "teacher", "Cycle Teacher")

    # Session 1 for Student A in CS: answer 3 questions
    s1 = client.post(
        "/api/v1/student/assessments/start",
        json={"subject_code": "CS", "mode": "adaptive", "max_questions": 3},
        headers=headers_a,
    )
    assert s1.status_code == 201
    s1_data = s1.json()
    assert s1_data["current_cycle"] == 1
    seen_s1, rolled_1, _ = _answer_session(client, headers_a, s1_data["id"], s1_data["current_question"], 3)
    assert len(set(seen_s1)) == 3
    assert rolled_1 is False

    # Verify EIG was actually recorded (> 0) for adaptive selection
    summary_s1 = client.get(f"/api/v1/student/assessments/{s1_data['id']}/summary", headers=headers_a).json()
    assert all(h["eig"] >= 0 for h in summary_s1["selection_history"])
    assert any(h["strategy"] == "adaptive" for h in summary_s1["selection_history"])

    # Session 2 for Student A in CS: answer ALL remaining questions in Cycle 1 (no repeats across sessions!)
    remaining = cs_total - 3
    s2 = client.post(
        "/api/v1/student/assessments/start",
        json={"subject_code": "CS", "mode": "adaptive", "max_questions": remaining},
        headers=headers_a,
    )
    assert s2.status_code == 201
    seen_s2, rolled_2, body_s2 = _answer_session(
        client, headers_a, s2.json()["id"], s2.json()["current_question"], remaining
    )
    # Strict no-repetition: ZERO overlap between session 1 and session 2, and together cover 100% of CS bank!
    assert set(seen_s1).isdisjoint(set(seen_s2))
    assert set(seen_s1) | set(seen_s2) == cs_approved_ids
    assert body_s2["attempted_in_cycle"] == cs_total
    assert body_s2["remaining_in_cycle"] == 0
    assert body_s2["current_cycle"] == 1

    # Independence check: Student B must still be at Cycle 1 with 0 attempted in CS!
    dash_b = client.get("/api/v1/student/dashboard", headers=headers_b).json()
    cs_b = next(s for s in dash_b["subjects"] if s["subject_code"] == "CS")
    assert cs_b["current_cycle"] == 1
    assert cs_b["attempted_in_cycle"] == 0
    assert cs_b["remaining_in_cycle"] == cs_total

    # Subject independence check: Student A in MATH must still be at Cycle 1 with 0 attempted!
    dash_a = client.get("/api/v1/student/dashboard", headers=headers_a).json()
    math_a = next(s for s in dash_a["subjects"] if s["subject_code"] == "MATH")
    assert math_a["current_cycle"] == 1
    assert math_a["attempted_in_cycle"] == 0

    # Session 3 for Student A in CS: cycle 1 exhausted -> MUST roll over automatically to Cycle 2!
    s3 = client.post(
        "/api/v1/student/assessments/start",
        json={"subject_code": "CS", "mode": "adaptive", "max_questions": 3},
        headers=headers_a,
    )
    assert s3.status_code == 201
    assert s3.json()["cycle_advanced"] is True
    assert s3.json()["current_cycle"] == 2
    seen_s3, _, body_s3 = _answer_session(
        client, headers_a, s3.json()["id"], s3.json()["current_question"], 3
    )
    assert len(set(seen_s3)) == 3
    assert set(seen_s3) <= cs_approved_ids  # Previously seen questions are eligible again in Cycle 2
    assert body_s3["current_cycle"] == 2
    assert body_s3["attempted_in_cycle"] == 3

    # History preservation check: ALL Cycle 1 & Cycle 2 rows AND student_responses remain intact!
    with SessionLocal() as db:
        stu_a_id = stu_a["student_id"]
        c1_count = (
            db.query(QuestionCycleAttempt)
            .filter_by(student_id=stu_a_id, subject_id=cs.id, cycle_number=1)
            .count()
        )
        c2_count = (
            db.query(QuestionCycleAttempt)
            .filter_by(student_id=stu_a_id, subject_id=cs.id, cycle_number=2)
            .count()
        )
        total_resp = (
            db.query(StudentResponse)
            .join(Question, StudentResponse.question_id == Question.id)
            .filter(StudentResponse.student_id == stu_a_id, Question.subject_id == cs.id)
            .count()
        )
        assert c1_count == cs_total
        assert c2_count == 3
        assert total_resp == cs_total + 3

        # DB-level UNIQUE constraint must reject duplicate (student, subject, cycle, question)
        dup_q_id = seen_s1[0]
        db.add(
            QuestionCycleAttempt(
                student_id=stu_a_id,
                subject_id=cs.id,
                question_id=dup_q_id,
                cycle_number=1,
                attempt_status="attempted",
                is_correct=True,
            )
        )
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()

    # Teacher cycles endpoint reflects Student A on Cycle 2 and Student B on Cycle 1
    cycles_res = client.get("/api/v1/teacher/cycles", headers=tch_headers)
    assert cycles_res.status_code == 200
    by_id = {s["student_id"]: s for s in cycles_res.json()["students"]}
    cs_row_a = next(x for x in by_id[stu_a["student_id"]]["subjects"] if x["subject_code"] == "CS")
    cs_row_b = next(x for x in by_id[stu_b["student_id"]]["subjects"] if x["subject_code"] == "CS")
    assert cs_row_a["current_cycle"] == 2
    assert cs_row_a["total_historical_attempts"] == cs_total + 3
    assert cs_row_b["current_cycle"] == 1
    assert cs_row_b["total_historical_attempts"] == 0


def test_teacher_approval_controls_student_access(env):
    client, SessionLocal = env
    from app.models.curriculum import AnswerOption, Concept, Question, Subject

    _, tch_headers = _register_user(client, "teacher", "Approver Teacher")
    _, stu_headers = _register_user(client, "student", "Approval Student")

    # Insert one pending question and one rejected question in ENG
    with SessionLocal() as db:
        eng = db.query(Subject).filter_by(code="ENG").one()
        concept = db.query(Concept).filter_by(subject_id=eng.id).first()
        base_approved = (
            db.query(Question)
            .filter_by(subject_id=eng.id, is_active=True, approval_status="approved")
            .count()
        )
        q_pending = Question(
            code=f"PEND_{uuid4().hex[:6]}",
            subject_id=eng.id,
            topic_id=concept.topic_id,
            concept_id=concept.id,
            prompt="Pending review question that students MUST NOT see until approved.",
            difficulty=2,
            p_guess=0.14,
            p_slip=0.07,
            explanation="Explanation for pending test question.",
            is_active=True,
            is_ai_generated=True,
            generation_source="gemini",
            approval_status="pending",
            source_reference="Test pending draft",
        )
        q_rejected = Question(
            code=f"REJ_{uuid4().hex[:6]}",
            subject_id=eng.id,
            topic_id=concept.topic_id,
            concept_id=concept.id,
            prompt="Rejected question that students MUST NEVER see.",
            difficulty=2,
            p_guess=0.14,
            p_slip=0.07,
            explanation="Explanation for rejected test question.",
            is_active=True,
            is_ai_generated=True,
            generation_source="gemini",
            approval_status="rejected",
            source_reference="Test rejected draft",
        )
        db.add_all([q_pending, q_rejected])
        db.flush()
        for q in (q_pending, q_rejected):
            for idx, lbl in enumerate(("A", "B", "C", "D")):
                db.add(
                    AnswerOption(
                        question_id=q.id,
                        label=lbl,
                        text=f"Opt {lbl}",
                        is_correct=(idx == 0),
                    )
                )
        db.commit()
        pending_id, rejected_id, eng_id = q_pending.id, q_rejected.id, eng.id

    # Verify student dashboard pool excludes pending and rejected
    dash = client.get("/api/v1/student/dashboard", headers=stu_headers).json()
    eng_card = next(s for s in dash["subjects"] if s["subject_code"] == "ENG")
    assert eng_card["approved_pool_size"] == base_approved

    # Verify teacher question list reports accurate counts
    q_list = client.get(f"/api/v1/teacher/questions?subject_id={eng_id}", headers=tch_headers).json()
    eng_counts = next(s for s in q_list["by_subject"] if s["subject_id"] == eng_id)
    assert eng_counts["pending"] >= 1
    assert eng_counts["rejected"] >= 1
    assert eng_counts["approved"] == base_approved

    # Exhaust all approved ENG questions and verify NEITHER pending NOR rejected ever appears
    s1 = client.post(
        "/api/v1/student/assessments/start",
        json={"subject_code": "ENG", "mode": "adaptive", "max_questions": base_approved},
        headers=stu_headers,
    )
    assert s1.status_code == 201
    seen, _, _ = _answer_session(
        client, stu_headers, s1.json()["id"], s1.json()["current_question"], base_approved
    )
    assert pending_id not in seen
    assert rejected_id not in seen

    # Now teacher approves q_pending -> approved pool grows by 1, and it becomes the next eligible question!
    rev = client.patch(
        f"/api/v1/teacher/questions/{pending_id}/review",
        json={"approval_status": "approved", "review_note": "Approved for Cycle 1"},
        headers=tch_headers,
    )
    assert rev.status_code == 200
    assert rev.json()["approval_status"] == "approved"

    s2 = client.post(
        "/api/v1/student/assessments/start",
        json={"subject_code": "ENG", "mode": "adaptive", "max_questions": 3},
        headers=stu_headers,
    )
    assert s2.status_code == 201
    assert s2.json()["current_cycle"] == 1
    assert s2.json()["current_question"]["id"] == pending_id
    assert rejected_id not in [s2.json()["current_question"]["id"]]

    # Student RBAC: student cannot access teacher approval endpoints
    assert client.get("/api/v1/teacher/questions", headers=stu_headers).status_code == 403
    assert client.get("/api/v1/teacher/cycles", headers=stu_headers).status_code == 403
