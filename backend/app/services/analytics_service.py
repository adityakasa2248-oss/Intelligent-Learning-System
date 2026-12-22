"""Multi-subject student and complete teacher analytics service."""

from collections import defaultdict
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.intelligence.bkt import classify_mastery_level
from app.models.assessment import (
    AssessmentSession,
    QuestionCycleAttempt,
    QuestionSelectionHistory,
    SessionStatus,
    StudentResponse,
    StudentSubjectCycle,
)
from app.models.curriculum import AnswerOption, Concept, Question, Subject, Topic
from app.models.user import Student, Teacher
from app.services.ai_question_generator import (
    build_generation_context,
    generate_and_persist_question,
)
from app.services.assessment_service import (
    ensure_student_mastery_records,
    get_cycle_progress,
    get_student_misconceptions,
    serialize_mastery_list,
)


def list_active_subjects(db: Session) -> list[dict]:
    """Return all active subjects with their topic, concept, and question counts."""
    subjects = (
        db.query(Subject)
        .options(joinedload(Subject.topics))
        .filter(Subject.is_active.is_(True))
        .order_by(Subject.display_order, Subject.id)
        .all()
    )
    concept_counts: dict[int, int] = defaultdict(int)
    for (sid,) in db.query(Concept.subject_id).all():
        concept_counts[sid] += 1
    question_counts: dict[int, int] = defaultdict(int)
    for (sid,) in (
        db.query(Question.subject_id)
        .filter(Question.is_active.is_(True), Question.approval_status == "approved")
        .all()
    ):
        question_counts[sid] += 1

    return [
        {
            "id": s.id,
            "code": s.code,
            "name": s.name,
            "description": s.description,
            "accent_color": s.accent_color,
            "topics_count": len(s.topics),
            "concepts_count": concept_counts[s.id],
            "questions_count": question_counts[s.id],
            "topics": [
                {"id": t.id, "code": t.code, "name": t.name, "description": t.description}
                for t in sorted(s.topics, key=lambda x: (x.display_order, x.id))
            ],
        }
        for s in subjects
    ]


def _serialize_session_brief(s: AssessmentSession, subject_map: dict[int, Subject]) -> dict:
    subj = subject_map.get(s.subject_id)
    return {
        "id": s.id,
        "subject_id": s.subject_id,
        "subject_code": subj.code if subj else "",
        "subject_name": subj.name if subj else "",
        "status": s.status.value,
        "mode": s.mode.value,
        "total_questions": s.total_questions,
        "max_questions": s.max_questions,
        "correct_count": s.correct_count,
        "score_percent": round((s.correct_count / s.total_questions) * 100.0, 1)
        if s.total_questions > 0
        else 0.0,
        "started_at": s.started_at.isoformat(),
        "completed_at": s.completed_at.isoformat() if s.completed_at else None,
    }


def build_student_dashboard(db: Session, student: Student) -> dict:
    """Aggregate student overview with independent subject-wise cards and mastery estimates."""
    ensure_student_mastery_records(db, student.id)
    subjects = (
        db.query(Subject)
        .options(joinedload(Subject.topics))
        .filter(Subject.is_active.is_(True))
        .order_by(Subject.display_order, Subject.id)
        .all()
    )
    subject_map = {s.id: s for s in subjects}

    question_counts: dict[int, int] = defaultdict(int)
    for (sid,) in (
        db.query(Question.subject_id)
        .filter(Question.is_active.is_(True), Question.approval_status == "approved")
        .all()
    ):
        question_counts[sid] += 1

    all_mastery = serialize_mastery_list(db, student.id)
    mastery_by_subject: dict[int, list[dict]] = defaultdict(list)
    for m in all_mastery:
        mastery_by_subject[m["subject_id"]].append(m)

    sessions = (
        db.query(AssessmentSession)
        .filter(AssessmentSession.student_id == student.id)
        .order_by(AssessmentSession.started_at.desc())
        .all()
    )
    sessions_by_subject: dict[int, list[AssessmentSession]] = defaultdict(list)
    for s in sessions:
        sessions_by_subject[s.subject_id].append(s)

    subject_cards = []
    subjects_attempted = 0
    for s in subjects:
        s_mastery = mastery_by_subject[s.id]
        s_sessions = sessions_by_subject[s.id]
        s_attempts = sum(m["attempts_count"] for m in s_mastery)
        s_correct = sum(m["correct_count"] for m in s_mastery)
        s_avg_m = (
            round(sum(m["mastery_probability"] for m in s_mastery) / len(s_mastery), 4)
            if s_mastery
            else 0.0
        )
        active_s = next((x for x in s_sessions if x.status == SessionStatus.IN_PROGRESS), None)
        completed_s = sum(1 for x in s_sessions if x.status == SessionStatus.COMPLETED)
        if s_attempts > 0 or len(s_sessions) > 0:
            subjects_attempted += 1
        cycle_info = get_cycle_progress(db, student.id, s.id)

        subject_cards.append(
            {
                "subject_id": s.id,
                "subject_code": s.code,
                "subject_name": s.name,
                "description": s.description,
                "accent_color": s.accent_color,
                "topics_count": len(s.topics),
                "concepts_count": len(s_mastery),
                "questions_count": cycle_info["approved_pool_size"],
                "average_mastery": s_avg_m,
                "attempts_count": s_attempts,
                "correct_count": s_correct,
                "accuracy_percent": round((s_correct / s_attempts) * 100.0, 1) if s_attempts else 0.0,
                "completed_assessments": completed_s,
                "active_session_id": active_s.id if active_s else None,
                "active_session_progress": (
                    f"{active_s.total_questions}/{active_s.max_questions}" if active_s else None
                ),
                "weak_concepts_count": sum(1 for m in s_mastery if m["mastery_probability"] < 0.6),
                "mastered_concepts_count": sum(
                    1 for m in s_mastery if m["mastery_probability"] >= 0.8
                ),
                "current_cycle": cycle_info["current_cycle"],
                "attempted_in_cycle": cycle_info["attempted_in_cycle"],
                "approved_pool_size": cycle_info["approved_pool_size"],
                "remaining_in_cycle": cycle_info["remaining_in_cycle"],
            }
        )

    avg_mastery = (
        round(sum(m["mastery_probability"] for m in all_mastery) / len(all_mastery), 4)
        if all_mastery
        else 0.0
    )
    weak_concepts = sorted(
        [m for m in all_mastery if m["mastery_probability"] < 0.6],
        key=lambda m: m["mastery_probability"],
    )

    active_session = next((s for s in sessions if s.status == SessionStatus.IN_PROGRESS), None)
    completed_count = sum(1 for s in sessions if s.status == SessionStatus.COMPLETED)

    total_responses = sum(m["attempts_count"] for m in all_mastery)
    correct_responses = sum(m["correct_count"] for m in all_mastery)
    overall_acc = round((correct_responses / total_responses) * 100.0, 1) if total_responses else 0.0

    misconceptions = get_student_misconceptions(db, student.id)
    recent_sessions = [_serialize_session_brief(s, subject_map) for s in sessions[:15]]

    return {
        "student_id": student.id,
        "student_code": student.student_code,
        "full_name": student.user.full_name,
        "grade_level": student.grade_level,
        "learning_goal": student.learning_goal,
        "active_session_id": active_session.id if active_session else None,
        "completed_assessments": completed_count,
        "total_responses": total_responses,
        "overall_accuracy_percent": overall_acc,
        "average_mastery": avg_mastery,
        "subjects_attempted": subjects_attempted,
        "subjects": subject_cards,
        "mastery": all_mastery,
        "weak_concepts": weak_concepts,
        "misconceptions": misconceptions,
        "recent_sessions": recent_sessions,
    }


def build_student_subject_detail(db: Session, student: Student, subject_id: int) -> dict:
    """Return subject-specific mastery, topic breakdown, misconceptions, and session history for a student."""
    subject = (
        db.query(Subject)
        .options(joinedload(Subject.topics))
        .filter(Subject.id == subject_id, Subject.is_active.is_(True))
        .first()
    )
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    subject_map = {subject.id: subject}
    mastery = serialize_mastery_list(db, student.id, subject_id=subject.id)
    avg_mastery = (
        round(sum(m["mastery_probability"] for m in mastery) / len(mastery), 4)
        if mastery
        else 0.0
    )
    total_resp = sum(m["attempts_count"] for m in mastery)
    total_corr = sum(m["correct_count"] for m in mastery)
    acc = round((total_corr / total_resp) * 100.0, 1) if total_resp else 0.0

    strengths = sorted(
        [m for m in mastery if m["mastery_probability"] >= 0.70],
        key=lambda m: -m["mastery_probability"],
    )
    weak_concepts = sorted(
        [m for m in mastery if m["mastery_probability"] < 0.60],
        key=lambda m: m["mastery_probability"],
    )

    by_topic: dict[int, list[dict]] = defaultdict(list)
    for m in mastery:
        by_topic[m["topic_id"]].append(m)
    topics_out = []
    for t in sorted(subject.topics, key=lambda x: (x.display_order, x.id)):
        t_concepts = by_topic[t.id]
        t_avg = (
            round(sum(c["mastery_probability"] for c in t_concepts) / len(t_concepts), 4)
            if t_concepts
            else 0.0
        )
        t_att = sum(c["attempts_count"] for c in t_concepts)
        t_cor = sum(c["correct_count"] for c in t_concepts)
        topics_out.append(
            {
                "topic_id": t.id,
                "topic_code": t.code,
                "topic_name": t.name,
                "description": t.description,
                "average_mastery": t_avg,
                "attempts_count": t_att,
                "correct_count": t_cor,
                "concepts": t_concepts,
            }
        )

    sessions = (
        db.query(AssessmentSession)
        .filter(
            AssessmentSession.student_id == student.id,
            AssessmentSession.subject_id == subject.id,
        )
        .order_by(AssessmentSession.started_at.desc())
        .all()
    )
    active_s = next((s for s in sessions if s.status == SessionStatus.IN_PROGRESS), None)
    completed_count = sum(1 for s in sessions if s.status == SessionStatus.COMPLETED)
    misconceptions = get_student_misconceptions(db, student.id, subject_id=subject.id)
    cycle_info = get_cycle_progress(db, student.id, subject.id)

    return {
        "subject_id": subject.id,
        "subject_code": subject.code,
        "subject_name": subject.name,
        "description": subject.description,
        "accent_color": subject.accent_color,
        "average_mastery": avg_mastery,
        "overall_accuracy_percent": acc,
        "total_responses": total_resp,
        "completed_assessments": completed_count,
        "active_session_id": active_s.id if active_s else None,
        "current_cycle": cycle_info["current_cycle"],
        "attempted_in_cycle": cycle_info["attempted_in_cycle"],
        "approved_pool_size": cycle_info["approved_pool_size"],
        "remaining_in_cycle": cycle_info["remaining_in_cycle"],
        "topics": topics_out,
        "mastery": mastery,
        "strengths": strengths,
        "weak_concepts": weak_concepts,
        "misconceptions": misconceptions,
        "sessions": [_serialize_session_brief(s, subject_map) for s in sessions],
    }


def build_teacher_overview(db: Session) -> dict:
    """Aggregate complete multi-subject classroom analytics for the teacher portal."""
    students = db.query(Student).options(joinedload(Student.user)).all()
    subjects = (
        db.query(Subject)
        .filter(Subject.is_active.is_(True))
        .order_by(Subject.display_order, Subject.id)
        .all()
    )
    concepts = (
        db.query(Concept)
        .options(joinedload(Concept.subject), joinedload(Concept.topic))
        .order_by(Concept.subject_id, Concept.display_order, Concept.id)
        .all()
    )
    sessions = db.query(AssessmentSession).all()
    completed_sessions = [s for s in sessions if s.status == SessionStatus.COMPLETED]
    in_progress_sessions = [s for s in sessions if s.status == SessionStatus.IN_PROGRESS]
    total_responses = db.query(StudentResponse).count()

    avg_score = 0.0
    scored_sessions = [s for s in completed_sessions if s.total_questions > 0]
    if scored_sessions:
        avg_score = round(
            sum((s.correct_count / s.total_questions) * 100.0 for s in scored_sessions)
            / len(scored_sessions),
            1,
        )

    mastery_by_concept: dict[int, list[float]] = defaultdict(list)
    attempts_by_concept: dict[int, int] = defaultdict(int)
    correct_by_concept: dict[int, int] = defaultdict(int)

    for student in students:
        for row in ensure_student_mastery_records(db, student.id):
            mastery_by_concept[row.concept_id].append(row.mastery_probability)
            attempts_by_concept[row.concept_id] += row.attempts_count
            correct_by_concept[row.concept_id] += row.correct_count

    concept_mastery_avg = []
    for concept in concepts:
        vals = mastery_by_concept[concept.id]
        avg_m = round(sum(vals) / len(vals), 4) if vals else concept.p_l0
        att = attempts_by_concept[concept.id]
        cor = correct_by_concept[concept.id]
        concept_mastery_avg.append(
            {
                "concept_id": concept.id,
                "concept_code": concept.code,
                "concept_name": concept.name,
                "subject_id": concept.subject_id,
                "subject_name": concept.subject.name,
                "topic_name": concept.topic.name,
                "average_mastery": avg_m,
                "level": classify_mastery_level(avg_m),
                "total_attempts": att,
                "accuracy_percent": round((cor / att) * 100.0, 1) if att > 0 else 0.0,
                "students_needing_support": sum(1 for v in vals if v < 0.6),
            }
        )

    weak_concepts = sorted(
        [c for c in concept_mastery_avg if c["average_mastery"] < 0.65],
        key=lambda c: c["average_mastery"],
    )

    # Subject-wise performance summary computed directly from stored mastery & sessions
    subject_performance_summary = []
    for subj in subjects:
        s_concepts = [c for c in concept_mastery_avg if c["subject_id"] == subj.id]
        s_avg_m = (
            round(sum(c["average_mastery"] for c in s_concepts) / len(s_concepts), 4)
            if s_concepts
            else 0.0
        )
        s_attempts = sum(c["total_attempts"] for c in s_concepts)
        s_correct = sum(correct_by_concept[c["concept_id"]] for c in s_concepts)
        s_completed = sum(1 for s in completed_sessions if s.subject_id == subj.id)
        s_weak = sum(1 for c in s_concepts if c["average_mastery"] < 0.65)
        subject_performance_summary.append(
            {
                "subject_id": subj.id,
                "subject_code": subj.code,
                "subject_name": subj.name,
                "accent_color": subj.accent_color,
                "average_mastery": s_avg_m,
                "accuracy_percent": round((s_correct / s_attempts) * 100.0, 1) if s_attempts else 0.0,
                "total_attempts": s_attempts,
                "completed_assessments": s_completed,
                "weak_concepts_count": s_weak,
                "concepts_count": len(s_concepts),
            }
        )

    overall_average_mastery = (
        round(
            sum(s["average_mastery"] for s in subject_performance_summary)
            / len(subject_performance_summary),
            4,
        )
        if subject_performance_summary
        else 0.0
    )

    misc_counts: dict[str, dict] = {}
    student_performance = []
    students_requiring_attention = []
    subject_name_map = {s.id: s.name for s in subjects}

    for student in students:
        mastery_list = serialize_mastery_list(db, student.id)
        s_sessions = [s for s in sessions if s.student_id == student.id]
        s_completed = [s for s in s_sessions if s.status == SessionStatus.COMPLETED]
        total_q = sum(s.total_questions for s in s_sessions)
        total_c = sum(s.correct_count for s in s_sessions)
        avg_m = (
            round(sum(m["mastery_probability"] for m in mastery_list) / len(mastery_list), 4)
            if mastery_list
            else 0.0
        )

        # Subjects attempted by this student
        attempted_subject_ids = sorted(
            {m["subject_id"] for m in mastery_list if m["attempts_count"] > 0}
            | {s.subject_id for s in s_sessions}
        )
        attempted_subject_names = [subject_name_map[sid] for sid in attempted_subject_ids if sid in subject_name_map]

        # Weakest subject (among attempted if any, else all)
        subj_masteries: dict[int, list[float]] = defaultdict(list)
        for m in mastery_list:
            subj_masteries[m["subject_id"]].append(m["mastery_probability"])
        weakest_subj_id = min(
            subj_masteries,
            key=lambda sid: sum(subj_masteries[sid]) / len(subj_masteries[sid]),
        ) if subj_masteries else None
        weakest_subject_name = subject_name_map.get(weakest_subj_id) if weakest_subj_id else None
        weakest_concept = min(mastery_list, key=lambda m: m["mastery_probability"]) if mastery_list else None

        s_miscs = get_student_misconceptions(db, student.id)
        for m in s_miscs:
            c_obj = next((c for c in concepts if c.id == m["concept_id"]), None)
            entry = misc_counts.setdefault(
                m["code"],
                {
                    "code": m["code"],
                    "name": m["name"],
                    "concept_name": m["concept_name"],
                    "subject_id": c_obj.subject_id if c_obj else None,
                    "subject_name": c_obj.subject.name if c_obj else "",
                    "remediation_hint": m["remediation_hint"],
                    "affected_students": 0,
                    "total_occurrences": 0,
                    "repeated_pattern_students": 0,
                },
            )
            entry["affected_students"] += 1
            entry["total_occurrences"] += m["occurrence_count"]
            if m["status"] == "repeated_pattern":
                entry["repeated_pattern_students"] += 1

        perf = {
            "student_id": student.id,
            "student_code": student.student_code,
            "email": student.user.email,
            "full_name": student.user.full_name,
            "grade_level": student.grade_level,
            "learning_goal": student.learning_goal,
            "registered_at": student.user.created_at.isoformat() if student.user.created_at else None,
            "enrolled_subjects_count": len(subjects),
            "completed_assessments": len(s_completed),
            "total_questions_answered": total_q,
            "accuracy_percent": round((total_c / total_q) * 100.0, 1) if total_q > 0 else 0.0,
            "average_mastery": avg_m,
            "subjects_attempted_count": len(attempted_subject_names),
            "subjects_attempted_names": attempted_subject_names,
            "weakest_subject": weakest_subject_name,
            "weakest_concept": weakest_concept["concept_name"] if weakest_concept else None,
            "weakest_mastery": weakest_concept["mastery_probability"] if weakest_concept else None,
            "misconception_count": len(s_miscs),
        }
        student_performance.append(perf)

        if avg_m < 0.60 or (weakest_concept and weakest_concept["mastery_probability"] < 0.45):
            students_requiring_attention.append(perf)

    student_performance.sort(key=lambda s: (s["average_mastery"], s["full_name"]))
    students_requiring_attention.sort(key=lambda s: (s["average_mastery"], -s["misconception_count"]))
    common_misconceptions = sorted(
        misc_counts.values(),
        key=lambda m: (m["total_occurrences"], m["affected_students"]),
        reverse=True,
    )

    # Classroom-wide AI-generated question analytics
    ai_questions_all = (
        db.query(Question).filter(Question.is_ai_generated.is_(True)).all()
    )
    ai_q_ids = {q.id for q in ai_questions_all}
    all_resps = db.query(StudentResponse.question_id, StudentResponse.is_correct).all()
    ai_att = sum(1 for qid, _ in all_resps if qid in ai_q_ids)
    ai_cor = sum(1 for qid, ok in all_resps if qid in ai_q_ids and ok)
    seed_att = sum(1 for qid, _ in all_resps if qid not in ai_q_ids)
    seed_cor = sum(1 for qid, ok in all_resps if qid not in ai_q_ids and ok)
    targeted_concept_ids = {q.concept_id for q in ai_questions_all}
    ai_analytics = {
        "total_ai_questions_generated": len(ai_questions_all),
        "targeted_concepts_count": len(targeted_concept_ids),
        "ai_questions_attempted": ai_att,
        "ai_correct_count": ai_cor,
        "ai_accuracy_percent": round((ai_cor / ai_att) * 100.0, 1) if ai_att else 0.0,
        "predefined_questions_attempted": seed_att,
        "predefined_correct_count": seed_cor,
        "predefined_accuracy_percent": round((seed_cor / seed_att) * 100.0, 1) if seed_att else 0.0,
    }

    all_status_rows = db.query(Question.approval_status).filter(Question.is_active.is_(True)).all()
    approval_counts = {"approved": 0, "pending": 0, "rejected": 0, "total": len(all_status_rows)}
    for (st,) in all_status_rows:
        if st in approval_counts:
            approval_counts[st] += 1

    return {
        "total_students": len(students),
        "total_subjects": len(subjects),
        "completed_assessments": len(completed_sessions),
        "in_progress_assessments": len(in_progress_sessions),
        "total_responses": total_responses,
        "overall_average_mastery": overall_average_mastery,
        "average_score_percent": avg_score,
        "approval_counts": approval_counts,
        "students_requiring_attention": students_requiring_attention[:10],
        "subject_performance_summary": subject_performance_summary,
        "ai_analytics": ai_analytics,
        "concept_mastery_avg": concept_mastery_avg,
        "weak_concepts": weak_concepts,
        "common_misconceptions": common_misconceptions,
        "student_performance": student_performance,
    }


def build_student_detail_for_teacher(db: Session, student_id: int) -> dict:
    """Return complete multi-subject student profile with BKT, predictions, misconceptions, and EIG."""
    student = (
        db.query(Student)
        .options(joinedload(Student.user))
        .filter(Student.id == student_id)
        .first()
    )
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    dashboard = build_student_dashboard(db, student)
    subjects = (
        db.query(Subject)
        .options(joinedload(Subject.topics))
        .filter(Subject.is_active.is_(True))
        .order_by(Subject.display_order, Subject.id)
        .all()
    )
    concepts = (
        db.query(Concept)
        .options(joinedload(Concept.subject), joinedload(Concept.topic))
        .order_by(Concept.subject_id, Concept.display_order, Concept.id)
        .all()
    )
    concept_by_id = {c.id: c for c in concepts}

    responses = (
        db.query(StudentResponse)
        .options(
            joinedload(StudentResponse.question),
            joinedload(StudentResponse.selected_option),
            joinedload(StudentResponse.misconception_tag),
        )
        .filter(StudentResponse.student_id == student.id)
        .order_by(StudentResponse.answered_at)
        .all()
    )

    selection_rows = (
        db.query(QuestionSelectionHistory)
        .filter(QuestionSelectionHistory.student_id == student.id)
        .all()
    )
    selection_by_key = {(s.session_id, s.question_id): s for s in selection_rows}

    sessions = (
        db.query(AssessmentSession)
        .filter(AssessmentSession.student_id == student.id)
        .order_by(AssessmentSession.started_at.desc())
        .all()
    )

    # Concept-wise BKT parameter summary paired with current mastery
    mastery_by_cid = {m["concept_id"]: m for m in dashboard["mastery"]}
    bkt_parameters = []
    for c in concepts:
        m = mastery_by_cid.get(c.id, {})
        bkt_parameters.append(
            {
                "concept_id": c.id,
                "concept_code": c.code,
                "concept_name": c.name,
                "subject_id": c.subject_id,
                "subject_name": c.subject.name,
                "topic_name": c.topic.name,
                "p_l0": c.p_l0,
                "p_t": c.p_t,
                "p_g": c.p_g,
                "p_s": c.p_s,
                "current_mastery": m.get("mastery_probability", c.p_l0),
                "level": m.get("level", classify_mastery_level(c.p_l0)),
                "attempts_count": m.get("attempts_count", 0),
                "correct_count": m.get("correct_count", 0),
                "accuracy_percent": m.get("accuracy_percent", 0.0),
            }
        )

    timeline = []
    full_response_trace = []
    trace_by_subject: dict[int, list[dict]] = defaultdict(list)

    pred_correct_hits = 0
    pred_prob_sum = 0.0
    brier_sum = 0.0
    eig_values = []
    entropy_reductions = []

    for idx, r in enumerate(responses, start=1):
        concept = concept_by_id.get(r.question.concept_id)
        sel = selection_by_key.get((r.session_id, r.question_id))
        outcome = 1.0 if r.is_correct else 0.0
        pred_prob_sum += r.predicted_p_correct
        brier_sum += (r.predicted_p_correct - outcome) ** 2
        if (r.predicted_p_correct >= 0.5) == r.is_correct:
            pred_correct_hits += 1

        eig_val = round(sel.eig, 4) if sel else None
        cur_ent = round(sel.current_entropy, 4) if sel else None
        exp_post_ent = round(sel.expected_posterior_entropy, 4) if sel else None
        ent_red = round(sel.current_entropy - sel.expected_posterior_entropy, 4) if sel else None
        if sel is not None:
            eig_values.append(sel.eig)
            entropy_reductions.append(sel.current_entropy - sel.expected_posterior_entropy)

        timeline.append(
            {
                "step": idx,
                "session_id": r.session_id,
                "subject_id": r.question.subject_id,
                "concept_name": concept.name if concept else "",
                "is_correct": r.is_correct,
                "prior_mastery": round(r.prior_mastery, 4),
                "next_mastery": round(r.next_mastery, 4),
                "predicted_p_correct": round(r.predicted_p_correct, 4),
                "eig": eig_val,
                "answered_at": r.answered_at.isoformat(),
            }
        )

        trace_entry = {
            "step": idx,
            "session_id": r.session_id,
            "subject_id": r.question.subject_id,
            "subject_name": concept.subject.name if concept else "",
            "topic_name": concept.topic.name if concept else "",
            "question_id": r.question_id,
            "question_code": r.question.code,
            "question_prompt": r.question.prompt,
            "concept_name": concept.name if concept else "",
            "difficulty": r.question.difficulty,
            "selected_option_label": r.selected_option.label if r.selected_option else "",
            "selected_option_text": r.selected_option.text if r.selected_option else "",
            "is_correct": r.is_correct,
            "predicted_p_correct": round(r.predicted_p_correct, 4),
            "prediction_hit": (r.predicted_p_correct >= 0.5) == r.is_correct,
            "bkt_prior": round(r.prior_mastery, 4),
            "bkt_posterior": round(r.posterior_mastery, 4),
            "bkt_next": round(r.next_mastery, 4),
            "bkt_delta": round(r.next_mastery - r.prior_mastery, 4),
            "p_guess": r.question.p_guess,
            "p_slip": r.question.p_slip,
            "p_transition": concept.p_t if concept else 0.0,
            "current_entropy": cur_ent,
            "expected_posterior_entropy": exp_post_ent,
            "eig": eig_val,
            "entropy_reduction": ent_red,
            "candidate_count": sel.candidate_count if sel else None,
            "strategy": sel.strategy if sel else None,
            "selection_reason": sel.selection_reason if sel else None,
            "misconception_code": r.misconception_tag.code if r.misconception_tag else None,
            "misconception_name": r.misconception_tag.name if r.misconception_tag else None,
            "is_ai_generated": bool(r.question.is_ai_generated),
            "generation_source": r.question.generation_source or "seed",
            "answered_at": r.answered_at.isoformat(),
        }
        full_response_trace.append(trace_entry)
        trace_by_subject[r.question.subject_id].append(trace_entry)

    # Build rich subject-wise reports strictly computed from stored DB rows
    subject_reports = []
    for subj in subjects:
        s_mastery = [m for m in dashboard["mastery"] if m["subject_id"] == subj.id]
        s_trace = trace_by_subject[subj.id]
        s_sessions = [s for s in sessions if s.subject_id == subj.id]
        s_completed = sum(1 for s in s_sessions if s.status == SessionStatus.COMPLETED)
        q_att = len(s_trace)
        q_cor = sum(1 for t in s_trace if t["is_correct"])
        q_inc = q_att - q_cor
        est_m = (
            round(sum(m["mastery_probability"] for m in s_mastery) / len(s_mastery), 4)
            if s_mastery
            else 0.0
        )

        # Topics attempted inside this subject
        by_topic: dict[int, list[dict]] = defaultdict(list)
        for m in s_mastery:
            by_topic[m["topic_id"]].append(m)
        topics_attempted = []
        for t in sorted(subj.topics, key=lambda x: (x.display_order, x.id)):
            t_cs = by_topic[t.id]
            t_att = sum(c["attempts_count"] for c in t_cs)
            t_cor = sum(c["correct_count"] for c in t_cs)
            t_avg = (
                round(sum(c["mastery_probability"] for c in t_cs) / len(t_cs), 4)
                if t_cs
                else 0.0
            )
            topics_attempted.append(
                {
                    "topic_id": t.id,
                    "topic_name": t.name,
                    "attempted": t_att > 0,
                    "average_mastery": t_avg,
                    "attempts_count": t_att,
                    "correct_count": t_cor,
                }
            )

        s_miscs = get_student_misconceptions(db, student.id, subject_id=subj.id)
        assessment_dates = [
            (s.completed_at or s.started_at).isoformat() for s in s_sessions
        ]
        progression = [
            {
                "step": i + 1,
                "concept_name": t["concept_name"],
                "mastery": round(t["bkt_next"] * 100, 1),
                "predicted": round(t["predicted_p_correct"] * 100, 1),
                "eig": t["eig"],
                "answered_at": t["answered_at"],
            }
            for i, t in enumerate(s_trace)
        ]

        cycle_info = get_cycle_progress(db, student.id, subj.id)
        subject_reports.append(
            {
                "subject_id": subj.id,
                "subject_code": subj.code,
                "subject_name": subj.name,
                "accent_color": subj.accent_color,
                "attempted": q_att > 0 or len(s_sessions) > 0,
                "estimated_mastery": est_m,
                "questions_attempted": q_att,
                "correct_count": q_cor,
                "incorrect_count": q_inc,
                "accuracy_percent": round((q_cor / q_att) * 100.0, 1) if q_att else 0.0,
                "completed_assessments": s_completed,
                "current_cycle": cycle_info["current_cycle"],
                "attempted_in_cycle": cycle_info["attempted_in_cycle"],
                "approved_pool_size": cycle_info["approved_pool_size"],
                "remaining_in_cycle": cycle_info["remaining_in_cycle"],
                "total_historical_attempts": cycle_info["total_historical_attempts"],
                "topics_attempted": topics_attempted,
                "concepts_mastered": [m for m in s_mastery if m["mastery_probability"] >= 0.80],
                "weak_concepts": sorted(
                    [m for m in s_mastery if m["mastery_probability"] < 0.60],
                    key=lambda m: m["mastery_probability"],
                ),
                "all_concepts": s_mastery,
                "assessment_dates": assessment_dates,
                "mastery_progression": progression,
                "misconceptions": s_miscs,
                "adaptive_question_history": s_trace,
            }
        )

    n = len(responses)
    total_correct = sum(1 for r in responses if r.is_correct)
    total_incorrect = n - total_correct

    # Topic-wise performance aggregation across all subjects
    topic_buckets: dict[int, dict] = {}
    for m in dashboard["mastery"]:
        tid = m["topic_id"]
        bucket = topic_buckets.setdefault(
            tid,
            {
                "topic_id": tid,
                "topic_name": m["topic_name"],
                "subject_id": m["subject_id"],
                "subject_name": m["subject_name"],
                "masteries": [],
                "attempts_count": 0,
                "correct_count": 0,
            },
        )
        bucket["masteries"].append(m["mastery_probability"])
        bucket["attempts_count"] += m["attempts_count"]
        bucket["correct_count"] += m["correct_count"]
    topic_performance = [
        {
            "topic_id": b["topic_id"],
            "topic_name": b["topic_name"],
            "subject_id": b["subject_id"],
            "subject_name": b["subject_name"],
            "average_mastery": round(sum(b["masteries"]) / len(b["masteries"]), 4)
            if b["masteries"]
            else 0.0,
            "attempts_count": b["attempts_count"],
            "correct_count": b["correct_count"],
            "accuracy_percent": (
                round((b["correct_count"] / b["attempts_count"]) * 100.0, 1)
                if b["attempts_count"]
                else 0.0
            ),
        }
        for b in topic_buckets.values()
    ]

    # AI-generated question metrics & improvement tracking for this student
    ai_q_rows = (
        db.query(Question)
        .options(joinedload(Question.subject), joinedload(Question.topic), joinedload(Question.concept))
        .filter(
            Question.is_ai_generated.is_(True),
            Question.generated_for_student_id == student.id,
        )
        .order_by(Question.generated_at.desc(), Question.id.desc())
        .all()
    )
    resp_by_qid = {r.question_id: r for r in responses}
    ai_questions_out = []
    ai_attempted = 0
    ai_correct = 0
    ai_deltas = []
    targeted_concepts_map: dict[int, dict] = {}
    for q in ai_q_rows:
        resp = resp_by_qid.get(q.id)
        if resp:
            ai_attempted += 1
            if resp.is_correct:
                ai_correct += 1
            ai_deltas.append(resp.next_mastery - resp.prior_mastery)
        tc = targeted_concepts_map.setdefault(
            q.concept_id,
            {"concept_id": q.concept_id, "concept_name": q.concept.name, "subject_name": q.subject.name, "count": 0},
        )
        tc["count"] += 1
        ai_questions_out.append(
            {
                "question_id": q.id,
                "code": q.code,
                "generation_id": q.generation_id,
                "generation_source": q.generation_source,
                "generation_model": q.generation_model,
                "subject_name": q.subject.name,
                "topic_name": q.topic.name,
                "concept_name": q.concept.name,
                "prompt": q.prompt,
                "difficulty": q.difficulty,
                "is_validated": bool(q.is_validated),
                "generated_at": q.generated_at.isoformat() if q.generated_at else None,
                "attempted": resp is not None,
                "is_correct": resp.is_correct if resp else None,
                "mastery_before": round(resp.prior_mastery, 4) if resp else None,
                "mastery_after": round(resp.next_mastery, 4) if resp else None,
                "mastery_delta": round(resp.next_mastery - resp.prior_mastery, 4) if resp else None,
            }
        )

    seed_attempted = sum(1 for r in responses if not r.question.is_ai_generated)
    seed_correct = sum(1 for r in responses if (not r.question.is_ai_generated) and r.is_correct)
    ai_generated_summary = {
        "total_generated": len(ai_q_rows),
        "attempted_count": ai_attempted,
        "correct_count": ai_correct,
        "incorrect_count": ai_attempted - ai_correct,
        "accuracy_percent": round((ai_correct / ai_attempted) * 100.0, 1) if ai_attempted else 0.0,
        "predefined_attempted_count": seed_attempted,
        "predefined_accuracy_percent": (
            round((seed_correct / seed_attempted) * 100.0, 1) if seed_attempted else 0.0
        ),
        "avg_mastery_improvement": (
            round(sum(ai_deltas) / len(ai_deltas), 4) if ai_deltas else 0.0
        ),
        "total_mastery_improvement": round(sum(ai_deltas), 4) if ai_deltas else 0.0,
        "targeted_concepts": sorted(
            targeted_concepts_map.values(), key=lambda x: -x["count"]
        ),
    }

    prediction_summary = {
        "total_predictions": n,
        "prediction_accuracy_percent": round((pred_correct_hits / n) * 100.0, 1) if n else 0.0,
        "actual_accuracy_percent": dashboard["overall_accuracy_percent"],
        "avg_predicted_p_correct": round(pred_prob_sum / n, 4) if n else 0.0,
        "brier_score": round(brier_sum / n, 4) if n else 0.0,
    }
    information_gain_summary = {
        "total_questions_selected": len(eig_values),
        "total_eig_bits": round(sum(eig_values), 4) if eig_values else 0.0,
        "avg_eig_bits": round(sum(eig_values) / len(eig_values), 4) if eig_values else 0.0,
        "max_eig_bits": round(max(eig_values), 4) if eig_values else 0.0,
        "avg_entropy_reduction": (
            round(sum(entropy_reductions) / len(entropy_reductions), 4)
            if entropy_reductions
            else 0.0
        ),
    }

    return {
        "student_id": dashboard["student_id"],
        "student_code": dashboard["student_code"],
        "email": student.user.email,
        "full_name": dashboard["full_name"],
        "grade_level": dashboard["grade_level"],
        "completed_assessments": dashboard["completed_assessments"],
        "total_responses": dashboard["total_responses"],
        "correct_count": total_correct,
        "incorrect_count": total_incorrect,
        "overall_accuracy_percent": dashboard["overall_accuracy_percent"],
        "average_mastery": dashboard["average_mastery"],
        "subjects_attempted_count": dashboard["subjects_attempted"],
        "topic_performance": topic_performance,
        "ai_generated_summary": ai_generated_summary,
        "ai_generated_questions": ai_questions_out,
        "mastery": dashboard["mastery"],
        "weak_concepts": dashboard["weak_concepts"],
        "misconceptions": dashboard["misconceptions"],
        "sessions": dashboard["recent_sessions"],
        "mastery_timeline": timeline,
        "subject_reports": subject_reports,
        "bkt_parameters": bkt_parameters,
        "prediction_summary": prediction_summary,
        "information_gain_summary": information_gain_summary,
        "full_response_trace": full_response_trace,
    }


def build_all_students_full_reports(db: Session) -> dict:
    """Return full multi-subject diagnostic reports for every student."""
    students = db.query(Student).options(joinedload(Student.user)).order_by(Student.id).all()
    reports = [build_student_detail_for_teacher(db, s.id) for s in students]
    reports.sort(key=lambda r: (r["average_mastery"], r["full_name"]))
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_students": len(reports),
        "reports": reports,
    }


def list_teacher_questions(
    db: Session,
    subject_id: int | None = None,
    approval_status: str | None = None,
    source: str | None = None,
    search: str | None = None,
    limit: int = 200,
) -> dict:
    """List questions across all 5 subjects with approval counts for teacher review."""
    subjects = (
        db.query(Subject)
        .filter(Subject.is_active.is_(True))
        .order_by(Subject.display_order, Subject.id)
        .all()
    )
    counts_by_subject: dict[int, dict] = {
        s.id: {
            "subject_id": s.id,
            "subject_code": s.code,
            "subject_name": s.name,
            "approved": 0,
            "pending": 0,
            "rejected": 0,
            "total": 0,
        }
        for s in subjects
    }
    overall_counts = {"approved": 0, "pending": 0, "rejected": 0, "total": 0}
    for sid, st in (
        db.query(Question.subject_id, Question.approval_status)
        .filter(Question.is_active.is_(True))
        .all()
    ):
        overall_counts["total"] += 1
        if st in overall_counts:
            overall_counts[st] += 1
        if sid in counts_by_subject:
            counts_by_subject[sid]["total"] += 1
            if st in counts_by_subject[sid]:
                counts_by_subject[sid][st] += 1

    query = (
        db.query(Question)
        .options(
            joinedload(Question.subject),
            joinedload(Question.topic),
            joinedload(Question.concept),
            joinedload(Question.options),
        )
        .filter(Question.is_active.is_(True))
    )
    if subject_id is not None:
        query = query.filter(Question.subject_id == subject_id)
    if approval_status and approval_status in ("approved", "pending", "rejected"):
        query = query.filter(Question.approval_status == approval_status)
    if source:
        if source == "ai":
            query = query.filter(Question.is_ai_generated.is_(True))
        else:
            query = query.filter(Question.generation_source == source)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(Question.prompt.ilike(pattern) | Question.code.ilike(pattern))

    # Show pending items first so teachers immediately see what needs review
    rows = query.order_by(Question.id.desc()).all()
    status_rank = {"pending": 0, "rejected": 1, "approved": 2}
    rows.sort(key=lambda q: (status_rank.get(q.approval_status, 3), -q.id))
    total_matching = len(rows)
    sliced = rows[: max(1, min(limit, 500))]

    questions_out = [
        {
            "id": q.id,
            "code": q.code,
            "subject_id": q.subject_id,
            "subject_code": q.subject.code,
            "subject_name": q.subject.name,
            "topic_id": q.topic_id,
            "topic_name": q.topic.name,
            "concept_id": q.concept_id,
            "concept_name": q.concept.name,
            "prompt": q.prompt,
            "difficulty": q.difficulty,
            "explanation": q.explanation,
            "source_reference": q.source_reference or q.generation_source,
            "generation_source": q.generation_source,
            "is_ai_generated": bool(q.is_ai_generated),
            "approval_status": q.approval_status,
            "approved_at": q.approved_at.isoformat() if q.approved_at else None,
            "review_note": q.review_note,
            "created_at": q.created_at.isoformat() if q.created_at else None,
            "options": [
                {
                    "id": opt.id,
                    "label": opt.label,
                    "text": opt.text,
                    "is_correct": bool(opt.is_correct),
                }
                for opt in sorted(q.options, key=lambda o: o.label)
            ],
        }
        for q in sliced
    ]

    return {
        "counts": overall_counts,
        "by_subject": list(counts_by_subject.values()),
        "total_matching": total_matching,
        "returned_count": len(questions_out),
        "questions": questions_out,
    }


def review_question(
    db: Session,
    teacher: Teacher,
    question_id: int,
    approval_status: str,
    review_note: str | None = None,
) -> dict:
    """Approve, reject, or move a question back to pending status."""
    if approval_status not in ("approved", "pending", "rejected"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="approval_status must be 'approved', 'pending', or 'rejected'.",
        )
    question = (
        db.query(Question)
        .options(
            joinedload(Question.subject),
            joinedload(Question.topic),
            joinedload(Question.concept),
            joinedload(Question.options),
        )
        .filter(Question.id == question_id)
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")

    question.approval_status = approval_status
    question.approved_by_teacher_id = teacher.id
    question.approved_at = datetime.now(timezone.utc) if approval_status == "approved" else None
    question.review_note = review_note.strip() if review_note else None
    db.commit()
    db.refresh(question)

    return {
        "id": question.id,
        "code": question.code,
        "subject_name": question.subject.name,
        "topic_name": question.topic.name,
        "concept_name": question.concept.name,
        "approval_status": question.approval_status,
        "approved_at": question.approved_at.isoformat() if question.approved_at else None,
        "review_note": question.review_note,
    }


def generate_teacher_pending_questions(
    db: Session,
    subject_id: int,
    concept_id: int | None = None,
    count: int = 1,
) -> dict:
    """Generate 1..3 new Gemini AI questions into approval_status='pending' for teacher review."""
    settings = get_settings()
    if not settings.ai_generation_ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI question generation is not configured on the backend.",
        )

    subject = db.query(Subject).filter(Subject.id == subject_id, Subject.is_active.is_(True)).first()
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    if concept_id is not None:
        concepts = (
            db.query(Concept)
            .options(joinedload(Concept.subject), joinedload(Concept.topic))
            .filter(Concept.id == concept_id, Concept.subject_id == subject.id)
            .all()
        )
    else:
        concepts = (
            db.query(Concept)
            .options(joinedload(Concept.subject), joinedload(Concept.topic))
            .filter(Concept.subject_id == subject.id)
            .order_by(Concept.display_order, Concept.id)
            .all()
        )
    if not concepts:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No concepts found for subject.")

    safe_count = max(1, min(count, 3))
    created: list[dict] = []
    for i in range(safe_count):
        concept = concepts[i % len(concepts)]
        existing_prompts = [
            p for (p,) in db.query(Question.prompt).filter(Question.concept_id == concept.id).all()
        ]
        ctx = build_generation_context(
            db=db,
            concept=concept,
            student_id=None,
            session_id=None,
            current_mastery=0.50,
            previous_mistakes=[],
            attempted_prompts=existing_prompts[-20:],
        )
        new_q = generate_and_persist_question(
            db=db,
            context=ctx,
            settings=settings,
            approval_status="pending",
            source_reference=f"Teacher AI Draft ({settings.active_ai_model}) - {subject.name}",
        )
        if new_q is not None:
            created.append(
                {
                    "id": new_q.id,
                    "code": new_q.code,
                    "subject_name": subject.name,
                    "concept_name": concept.name,
                    "prompt": new_q.prompt,
                    "approval_status": new_q.approval_status,
                    "difficulty": new_q.difficulty,
                }
            )
    db.commit()
    return {
        "requested_count": safe_count,
        "generated_count": len(created),
        "approval_status": "pending",
        "questions": created,
    }


def build_all_students_cycle_progress(db: Session) -> dict:
    """Return per-student, per-subject question-cycle progress across all 5 subjects."""
    students = db.query(Student).options(joinedload(Student.user)).order_by(Student.id).all()
    subjects = (
        db.query(Subject)
        .filter(Subject.is_active.is_(True))
        .order_by(Subject.display_order, Subject.id)
        .all()
    )

    rows = []
    for student in students:
        subj_progress = []
        for subj in subjects:
            info = get_cycle_progress(db, student.id, subj.id)
            pool = info["approved_pool_size"]
            pct = round((info["attempted_in_cycle"] / pool) * 100.0, 1) if pool > 0 else 0.0
            subj_progress.append(
                {
                    "subject_id": subj.id,
                    "subject_code": subj.code,
                    "subject_name": subj.name,
                    "current_cycle": info["current_cycle"],
                    "attempted_in_cycle": info["attempted_in_cycle"],
                    "approved_pool_size": pool,
                    "remaining_in_cycle": info["remaining_in_cycle"],
                    "completion_percent": pct,
                    "total_historical_attempts": info["total_historical_attempts"],
                }
            )
        rows.append(
            {
                "student_id": student.id,
                "student_code": student.student_code,
                "full_name": student.user.full_name,
                "grade_level": student.grade_level,
                "subjects": subj_progress,
            }
        )

    return {
        "total_students": len(students),
        "subjects": [{"id": s.id, "code": s.code, "name": s.name} for s in subjects],
        "students": rows,
    }
