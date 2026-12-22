"""End-to-end multi-subject API & PostgreSQL integration tests.

Requires TEST_DATABASE_URL pointing to a PostgreSQL test database.
Automatically skipped if PostgreSQL is not configured in the environment.
"""

import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_URL = os.getenv("TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(
    not TEST_DB_URL.startswith("postgresql"),
    reason="Set TEST_DATABASE_URL to a PostgreSQL database to run API/DB integration tests.",
)


@pytest.fixture(scope="module")
def client():
    os.environ["DATABASE_URL"] = TEST_DB_URL
    os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-characters-long")
    # Keep deterministic integration tests offline; the dedicated AI test re-enables with mocks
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
        yield tc
    app.dependency_overrides.clear()
    engine.dispose()


def test_full_student_and_teacher_workflow(client):
    suffix = uuid4().hex[:6]
    # Register student
    stu_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"student_{suffix}@test.edu",
            "password": "StrongTestPassword123!",
            "full_name": "Aarav Test",
            "role": "student",
            "grade_level": "Grade 7",
            "consent_given": True,
        },
    )
    assert stu_res.status_code == 201
    stu_token = stu_res.json()["access_token"]
    stu_headers = {"Authorization": f"Bearer {stu_token}"}

    # Verify all 5 subjects exist
    subjects = client.get("/api/v1/subjects", headers=stu_headers).json()
    subj_by_code = {s["code"]: s for s in subjects}
    assert {"MATH", "SCI", "ENG", "SOC", "CS"} <= set(subj_by_code.keys())

    # Capture initial Science mastery BEFORE attempting Math
    dash_before = client.get("/api/v1/student/dashboard", headers=stu_headers).json()
    sci_initial = next(s["average_mastery"] for s in dash_before["subjects"] if s["subject_code"] == "SCI")

    # Start unfinished Math assessment (leave 1 question unanswered to test concurrent sessions)
    math_start = client.post(
        "/api/v1/student/assessments/start",
        json={"subject_code": "MATH", "mode": "adaptive", "max_questions": 4},
        headers=stu_headers,
    )
    assert math_start.status_code == 201
    math_session_id = math_start.json()["id"]
    math_q = math_start.json()["current_question"]
    assert math_q["subject_code"] == "MATH"

    # Answer 3 Math questions and verify every question belongs ONLY to MATH
    seen_math_ids = set()
    for _ in range(3):
        assert math_q["subject_code"] == "MATH"
        assert math_q["id"] not in seen_math_ids
        seen_math_ids.add(math_q["id"])
        ans = client.post(
            f"/api/v1/student/assessments/{math_session_id}/answer",
            json={
                "question_id": math_q["id"],
                "selected_option_id": math_q["options"][0]["id"],
            },
            headers=stu_headers,
        )
        assert ans.status_code == 200
        math_q = ans.json()["next_question"]

    # CRITICAL: Science mastery must remain COMPLETELY untouched after Math answers!
    dash_mid = client.get("/api/v1/student/dashboard", headers=stu_headers).json()
    sci_after_math = next(s["average_mastery"] for s in dash_mid["subjects"] if s["subject_code"] == "SCI")
    assert sci_after_math == pytest.approx(sci_initial, abs=1e-9)

    # Start & COMPLETE a Science assessment while Math session is still in_progress!
    sci_start = client.post(
        "/api/v1/student/assessments/start",
        json={"subject_code": "SCI", "mode": "adaptive", "max_questions": 3},
        headers=stu_headers,
    )
    assert sci_start.status_code == 201
    sci_session_id = sci_start.json()["id"]
    sci_q = sci_start.json()["current_question"]
    assert sci_q["subject_code"] == "SCI"
    for _ in range(3):
        assert sci_q["subject_code"] == "SCI"
        sci_ans = client.post(
            f"/api/v1/student/assessments/{sci_session_id}/answer",
            json={
                "question_id": sci_q["id"],
                "selected_option_id": sci_q["options"][0]["id"],
            },
            headers=stu_headers,
        )
        assert sci_ans.status_code == 200
        sci_body = sci_ans.json()
        sci_q = sci_body["next_question"]
    assert sci_body["session_status"] == "completed"

    # Math unfinished session must STILL be resumable!
    math_state = client.get(f"/api/v1/student/assessments/{math_session_id}", headers=stu_headers).json()
    assert math_state["status"] == "in_progress"
    assert math_state["current_question"] is not None

    # Finish Math's 4th question
    final_math = client.post(
        f"/api/v1/student/assessments/{math_session_id}/answer",
        json={
            "question_id": math_state["current_question"]["id"],
            "selected_option_id": math_state["current_question"]["options"][0]["id"],
        },
        headers=stu_headers,
    ).json()
    assert final_math["session_status"] == "completed"

    # Register teacher and verify RBAC + multi-subject overview + complete student profile
    tch_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"teacher_{suffix}@test.edu",
            "password": "StrongTeacherPassword123!",
            "full_name": "Ms. Sharma",
            "role": "teacher",
            "department": "Academics",
            "consent_given": True,
        },
    )
    assert tch_res.status_code == 201
    tch_headers = {"Authorization": f"Bearer {tch_res.json()['access_token']}"}

    assert client.get("/api/v1/teacher/overview", headers=stu_headers).status_code == 403
    assert client.get("/api/v1/teacher/reports/students", headers=stu_headers).status_code == 403

    overview = client.get("/api/v1/teacher/overview", headers=tch_headers).json()
    assert overview["total_students"] >= 1
    assert overview["total_subjects"] == 5
    assert overview["completed_assessments"] >= 2
    assert len(overview["subject_performance_summary"]) == 5

    reports_body = client.get("/api/v1/teacher/reports/students", headers=tch_headers).json()
    assert reports_body["total_students"] >= 1
    first_report = reports_body["reports"][0]
    assert len(first_report["subject_reports"]) == 5
    assert first_report["subjects_attempted_count"] == 2
    assert len(first_report["bkt_parameters"]) == 19
    assert len(first_report["full_response_trace"]) == 7  # 4 Math + 3 Science
    step0 = first_report["full_response_trace"][0]
    for key in ("bkt_prior", "bkt_posterior", "bkt_next", "predicted_p_correct", "eig", "current_entropy", "expected_posterior_entropy"):
        assert key in step0

    sim = client.post(
        "/api/v1/evaluation/simulate",
        json={"num_students": 15, "max_questions": 8, "seed": 7, "use_database_bank": True},
        headers=tch_headers,
    )
    assert sim.status_code == 200
    assert sim.json()["is_simulation"] is True


def test_ai_generation_targets_mistakes_and_falls_back_safely(client, monkeypatch):
    """Verify teacher-triggered AI drafts enter as pending, require approval before student use, and handle API failure safely."""
    from app.config import get_settings
    from app.services import ai_question_generator

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-mock-key-only")
    monkeypatch.setenv("AI_QUESTION_GEN_ENABLED", "true")
    get_settings.cache_clear()

    suffix = uuid4().hex[:6]
    stu_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"ai_student_{suffix}@test.edu",
            "password": "StrongTestPassword123!",
            "full_name": "AI Learner",
            "role": "student",
            "grade_level": "Grade 7",
            "consent_given": True,
        },
    )
    stu_headers = {"Authorization": f"Bearer {stu_res.json()['access_token']}"}
    tch_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"ai_teacher_{suffix}@test.edu",
            "password": "StrongTeacherPassword123!",
            "full_name": "Prof AI",
            "role": "teacher",
            "department": "Math",
            "consent_given": True,
        },
    )
    tch_headers = {"Authorization": f"Bearer {tch_res.json()['access_token']}"}

    generated_calls = []

    def fake_openai_call(context, settings, http_client=None):
        generated_calls.append(context.concept_code)
        idx = len(generated_calls)
        return {
            "subject_id": context.subject_id,
            "topic_id": context.topic_id,
            "concept_id": context.concept_id,
            "prompt": f"A unique diagnostic word challenge #{idx} ({suffix}) for {context.concept_name}: what is 2/7 + 3/7?"
            if context.concept_code == "FRAC_ADD"
            else f"Unique scenario #{idx} ({suffix}) assessing {context.concept_name}: pick the accurate statement.",
            "difficulty": context.target_difficulty,
            "p_guess": 0.16,
            "p_slip": 0.08,
            "explanation": "Step-by-step verified explanation demonstrating the core concept clearly.",
            "options": [
                {"label": "A", "text": "5/7" if context.concept_code == "FRAC_ADD" else f"Correct answer {idx}", "is_correct": True, "misconception_code": None, "feedback": "Well done!"},
                {"label": "B", "text": "5/14" if context.concept_code == "FRAC_ADD" else f"Distractor B {idx}", "is_correct": False, "misconception_code": context.available_misconceptions[0]["code"] if context.available_misconceptions else None, "feedback": "Review the rule."},
                {"label": "C", "text": "6/49" if context.concept_code == "FRAC_ADD" else f"Distractor C {idx}", "is_correct": False, "misconception_code": None, "feedback": "Try again."},
                {"label": "D", "text": "1/7" if context.concept_code == "FRAC_ADD" else f"Distractor D {idx}", "is_correct": False, "misconception_code": None, "feedback": "Check carefully."},
            ],
        }

    monkeypatch.setattr(ai_question_generator, "_call_openai_chat_completions", fake_openai_call)

    subjects = client.get("/api/v1/subjects", headers=tch_headers).json()
    math_subject = next(s for s in subjects if s["code"] == "MATH")
    before_pool = math_subject["questions_count"]

    # Teacher triggers AI draft generation -> lands in 'pending' status (NOT visible to students yet)
    gen_res = client.post(
        "/api/v1/teacher/questions/generate",
        json={"subject_id": math_subject["id"], "count": 2},
        headers=tch_headers,
    )
    assert gen_res.status_code == 200
    assert gen_res.json()["generated_count"] == 2
    assert gen_res.json()["approval_status"] == "pending"
    assert len(generated_calls) == 2

    # Pending questions must NOT expand student's approved pool
    dash_before = client.get("/api/v1/student/dashboard", headers=stu_headers).json()
    math_card_before = next(s for s in dash_before["subjects"] if s["subject_code"] == "MATH")
    assert math_card_before["approved_pool_size"] == before_pool

    # Approve one generated question; verify pool grows by exactly 1
    first_gen_id = gen_res.json()["questions"][0]["id"]
    rev = client.patch(
        f"/api/v1/teacher/questions/{first_gen_id}/review",
        json={"approval_status": "approved", "review_note": "Verified accurate"},
        headers=tch_headers,
    )
    assert rev.status_code == 200
    assert rev.json()["approval_status"] == "approved"

    dash_after = client.get("/api/v1/student/dashboard", headers=stu_headers).json()
    math_card_after = next(s for s in dash_after["subjects"] if s["subject_code"] == "MATH")
    assert math_card_after["approved_pool_size"] == before_pool + 1

    # Start student assessment and verify Teacher Portal AI analytics
    start_res = client.post(
        "/api/v1/student/assessments/start",
        json={"subject_code": "MATH", "mode": "adaptive", "max_questions": 3},
        headers=stu_headers,
    )
    assert start_res.status_code == 201
    session_id = start_res.json()["id"]
    first_q = start_res.json()["current_question"]

    ans_res = client.post(
        f"/api/v1/student/assessments/{session_id}/answer",
        json={"question_id": first_q["id"], "selected_option_id": first_q["options"][0]["id"]},
        headers=stu_headers,
    )
    assert ans_res.status_code == 200
    assert ans_res.json()["ai_generation_enabled"] is True

    ov = client.get("/api/v1/teacher/overview", headers=tch_headers).json()
    assert ov["ai_analytics"]["total_ai_questions_generated"] >= 2
    assert ov["approval_counts"]["pending"] >= 1

    # Simulate AI outage during teacher generation -> returns 0 drafts cleanly without crashing
    def broken_call(context, settings, http_client=None):
        return None

    monkeypatch.setattr(ai_question_generator, "_call_openai_chat_completions", broken_call)
    outage_res = client.post(
        "/api/v1/teacher/questions/generate",
        json={"subject_id": math_subject["id"], "count": 1},
        headers=tch_headers,
    )
    assert outage_res.status_code == 200
    assert outage_res.json()["generated_count"] == 0
    get_settings.cache_clear()
