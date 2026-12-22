"""Subject-scoped assessment workflow service orchestrating PostgreSQL + Intelligence Engine."""

from collections import defaultdict
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.intelligence.adaptive_selector import CandidateQuestion, select_next_question
from app.intelligence.bkt import classify_mastery_level, update_mastery
from app.intelligence.misconception_detection import ResponseObservation, detect_misconceptions
from app.intelligence.simulation import SimulatedConcept, SimulatedQuestion
from app.models.assessment import (
    AssessmentSession,
    QuestionCycleAttempt,
    QuestionSelectionHistory,
    SelectionMode,
    SessionStatus,
    StudentMastery,
    StudentResponse,
    StudentSubjectCycle,
)
from app.models.curriculum import AnswerOption, Concept, Question, Subject, Topic
from app.models.user import Student
from app.services.ai_question_generator import (
    build_generation_context,
    determine_weak_concept_targets,
    generate_and_persist_question,
)


def ensure_student_mastery_records(
    db: Session,
    student_id: int,
    subject_id: int | None = None,
) -> list[StudentMastery]:
    """Ensure concepts (optionally filtered to one subject) have StudentMastery rows initialized to P(L0)."""
    query = db.query(Concept).order_by(Concept.subject_id, Concept.display_order, Concept.id)
    if subject_id is not None:
        query = query.filter(Concept.subject_id == subject_id)
    concepts = query.all()

    existing = {
        m.concept_id: m
        for m in db.query(StudentMastery).filter(StudentMastery.student_id == student_id).all()
    }
    created = False
    for concept in concepts:
        if concept.id not in existing:
            record = StudentMastery(
                student_id=student_id,
                concept_id=concept.id,
                mastery_probability=concept.p_l0,
                attempts_count=0,
                correct_count=0,
            )
            db.add(record)
            existing[concept.id] = record
            created = True
    if created:
        db.flush()
    return [existing[c.id] for c in concepts]


def serialize_mastery_list(
    db: Session,
    student_id: int,
    subject_id: int | None = None,
) -> list[dict]:
    """Return ordered per-concept mastery estimates (optionally scoped to one subject)."""
    records = ensure_student_mastery_records(db, student_id, subject_id=subject_id)
    concepts = {
        c.id: c
        for c in db.query(Concept)
        .options(joinedload(Concept.subject), joinedload(Concept.topic))
        .all()
    }
    result: list[dict] = []
    for rec in records:
        concept = concepts[rec.concept_id]
        acc = (rec.correct_count / rec.attempts_count * 100.0) if rec.attempts_count > 0 else 0.0
        result.append(
            {
                "concept_id": concept.id,
                "concept_code": concept.code,
                "concept_name": concept.name,
                "subject_id": concept.subject_id,
                "subject_code": concept.subject.code,
                "subject_name": concept.subject.name,
                "topic_id": concept.topic_id,
                "topic_name": concept.topic.name,
                "mastery_probability": round(rec.mastery_probability, 4),
                "level": classify_mastery_level(rec.mastery_probability),
                "attempts_count": rec.attempts_count,
                "correct_count": rec.correct_count,
                "accuracy_percent": round(acc, 1),
            }
        )
    return result


def get_student_misconceptions(
    db: Session,
    student_id: int,
    session_id: int | None = None,
    subject_id: int | None = None,
) -> list[dict]:
    """Run misconception detection scoped optionally to a session or subject."""
    query = (
        db.query(StudentResponse)
        .options(
            joinedload(StudentResponse.question)
            .joinedload(Question.options)
            .joinedload(AnswerOption.misconception_tag),
            joinedload(StudentResponse.question).joinedload(Question.concept),
            joinedload(StudentResponse.misconception_tag),
        )
        .filter(StudentResponse.student_id == student_id)
    )
    if session_id is not None:
        query = query.filter(StudentResponse.session_id == session_id)
    if subject_id is not None:
        query = query.join(Question, StudentResponse.question_id == Question.id).filter(
            Question.subject_id == subject_id
        )
    responses = query.order_by(StudentResponse.answered_at).all()

    observations: list[ResponseObservation] = []
    for resp in responses:
        available_codes = tuple(
            sorted(
                {
                    opt.misconception_tag.code
                    for opt in resp.question.options
                    if opt.misconception_tag is not None
                }
            )
        )
        selected_tag = resp.misconception_tag
        observations.append(
            ResponseObservation(
                question_id=resp.question_id,
                concept_id=resp.question.concept_id,
                concept_name=resp.question.concept.name,
                is_correct=resp.is_correct,
                selected_misconception_code=selected_tag.code if selected_tag else None,
                selected_misconception_name=selected_tag.name if selected_tag else None,
                selected_misconception_description=selected_tag.description if selected_tag else None,
                remediation_hint=selected_tag.remediation_hint if selected_tag else "",
                available_misconception_codes=available_codes,
            )
        )

    findings = detect_misconceptions(observations)
    return [
        {
            "code": f.code,
            "name": f.name,
            "description": f.description,
            "remediation_hint": f.remediation_hint,
            "concept_id": f.concept_id,
            "concept_name": f.concept_name,
            "occurrence_count": f.occurrence_count,
            "opportunity_count": f.opportunity_count,
            "error_rate": f.error_rate,
            "evidence_score": f.evidence_score,
            "status": f.status,
            "interpretation": f.interpretation,
        }
        for f in findings
    ]


def get_or_create_student_subject_cycle(
    db: Session,
    student_id: int,
    subject_id: int,
    for_update: bool = False,
) -> StudentSubjectCycle:
    """Fetch or create the active question-cycle row for a (student, subject) pair."""
    query = db.query(StudentSubjectCycle).filter(
        StudentSubjectCycle.student_id == student_id,
        StudentSubjectCycle.subject_id == subject_id,
    )
    if for_update:
        query = query.with_for_update()
    row = query.first()
    if row is None:
        row = StudentSubjectCycle(
            student_id=student_id,
            subject_id=subject_id,
            current_cycle=1,
        )
        db.add(row)
        db.flush()
    return row


def _approved_questions_base_query(db: Session, subject_id: int, student_id: int | None = None):
    """Base query for teacher-approved, active questions eligible for a student in a subject."""
    query = db.query(Question).filter(
        Question.is_active.is_(True),
        Question.approval_status == "approved",
        Question.subject_id == subject_id,
    )
    if student_id is not None:
        query = query.filter(
            (Question.is_ai_generated.is_(False))
            | (Question.generated_for_student_id.is_(None))
            | (Question.generated_for_student_id == student_id)
        )
    else:
        query = query.filter(
            (Question.is_ai_generated.is_(False))
            | (Question.generated_for_student_id.is_(None))
        )
    return query


def get_cycle_progress(db: Session, student_id: int, subject_id: int) -> dict:
    """Return current cycle number, attempted count, approved pool size, and remaining count."""
    cycle_row = get_or_create_student_subject_cycle(db, student_id, subject_id)
    eligible_ids = {
        qid for (qid,) in _approved_questions_base_query(db, subject_id, student_id).with_entities(Question.id).all()
    }
    attempted_ids = {
        qid
        for (qid,) in db.query(QuestionCycleAttempt.question_id)
        .filter(
            QuestionCycleAttempt.student_id == student_id,
            QuestionCycleAttempt.subject_id == subject_id,
            QuestionCycleAttempt.cycle_number == cycle_row.current_cycle,
        )
        .all()
    }
    attempted_eligible = len(eligible_ids & attempted_ids)
    pool_size = len(eligible_ids)
    remaining = max(0, pool_size - attempted_eligible)
    total_historical = (
        db.query(QuestionCycleAttempt.id)
        .filter(
            QuestionCycleAttempt.student_id == student_id,
            QuestionCycleAttempt.subject_id == subject_id,
        )
        .count()
    )
    return {
        "current_cycle": cycle_row.current_cycle,
        "attempted_in_cycle": attempted_eligible,
        "approved_pool_size": pool_size,
        "remaining_in_cycle": remaining,
        "total_historical_attempts": total_historical,
    }


def _load_candidate_questions(
    db: Session,
    subject_id: int,
    student_id: int | None = None,
) -> list[CandidateQuestion]:
    """Load strictly approved, active questions eligible for this student & subject."""
    questions = (
        _approved_questions_base_query(db, subject_id, student_id)
        .options(joinedload(Question.concept))
        .order_by(Question.id)
        .all()
    )
    return [
        CandidateQuestion(
            question_id=q.id,
            code=q.code,
            concept_id=q.concept_id,
            concept_name=q.concept.name,
            difficulty=q.difficulty,
            p_guess=q.p_guess,
            p_slip=q.p_slip,
            p_transition=q.concept.p_t,
            subject_id=q.subject_id,
            topic_id=q.topic_id,
        )
        for q in questions
    ]


def _maybe_generate_adaptive_questions(
    db: Session,
    session: AssessmentSession,
    mastery_map: dict[int, float],
    used_ids: set[int],
    force_if_pool_empty: bool = False,
) -> int:
    """Dynamically generate validated AI questions targeting the student's weak concepts.

    Never crashes the assessment on API errors, timeouts, or missing API keys.
    Returns count of newly generated & persisted questions.
    """
    settings = get_settings()
    if not settings.ai_generation_ready or session.mode != SelectionMode.ADAPTIVE:
        return 0

    existing_ai_rows = (
        db.query(Question.concept_id)
        .filter(
            Question.generated_for_session_id == session.id,
            Question.is_ai_generated.is_(True),
        )
        .all()
    )
    ai_counts_by_concept: dict[int, int] = defaultdict(int)
    for (cid,) in existing_ai_rows:
        ai_counts_by_concept[cid] += 1
    total_ai_in_session = len(existing_ai_rows)
    remaining_budget = max(0, settings.AI_MAX_GENERATED_PER_SESSION - total_ai_in_session)
    if remaining_budget <= 0:
        return 0

    # Gather ALL past responses by this student in this subject so Gemini NEVER repeats past questions
    student_responses = (
        db.query(StudentResponse)
        .join(Question, StudentResponse.question_id == Question.id)
        .options(
            joinedload(StudentResponse.question),
            joinedload(StudentResponse.misconception_tag),
        )
        .filter(
            StudentResponse.student_id == session.student_id,
            Question.subject_id == session.subject_id,
        )
        .order_by(StudentResponse.answered_at)
        .all()
    )
    mistakes_by_concept: dict[int, int] = defaultdict(int)
    attempts_by_concept: dict[int, int] = defaultdict(int)
    mistake_notes_by_concept: dict[int, list[str]] = defaultdict(list)
    attempted_prompts_by_concept: dict[int, list[str]] = defaultdict(list)

    for resp in student_responses:
        cid = resp.question.concept_id
        attempted_prompts_by_concept[cid].append(resp.question.prompt)
        if resp.session_id == session.id:
            attempts_by_concept[cid] += 1
            if not resp.is_correct:
                mistakes_by_concept[cid] += 1
                note = resp.question.prompt
                if resp.misconception_tag:
                    note += f" (possible misconception: {resp.misconception_tag.name})"
                mistake_notes_by_concept[cid].append(note)
        elif not resp.is_correct:
            note = resp.question.prompt
            if resp.misconception_tag:
                note += f" (past misconception: {resp.misconception_tag.name})"
            mistake_notes_by_concept[cid].append(note)

    # Check if student already has unseen AI-generated questions for this session
    session_answered_qids = {
        r.question_id for r in student_responses if r.session_id == session.id
    }
    unseen_session_ai = (
        db.query(Question.id)
        .filter(
            Question.generated_for_session_id == session.id,
            Question.is_ai_generated.is_(True),
            ~Question.id.in_(used_ids | session_answered_qids) if (used_ids | session_answered_qids) else True,
        )
        .count()
    )

    targets = determine_weak_concept_targets(
        concept_mastery_map=mastery_map,
        session_mistakes_by_concept=mistakes_by_concept,
        session_attempts_by_concept=attempts_by_concept,
        session_ai_counts_by_concept=ai_counts_by_concept,
        max_remaining_budget=remaining_budget,
        ensure_fresh_item=(unseen_session_ai == 0),
    )
    if not targets and force_if_pool_empty and mastery_map:
        lowest_cid = min(mastery_map, key=lambda cid: mastery_map[cid])
        targets = [(lowest_cid, 1)]
    if not targets:
        return 0

    # Generate 1 fresh question per turn normally (2 when mistakes just triggered deficit) to keep latency crisp
    per_turn_cap = 2 if any(m > 0 for m in mistakes_by_concept.values()) else 1
    generated_count = 0
    concepts = {
        c.id: c
        for c in db.query(Concept)
        .options(joinedload(Concept.subject), joinedload(Concept.topic))
        .filter(Concept.id.in_([cid for cid, _ in targets]))
        .all()
    }
    for cid, desired in targets:
        if generated_count >= per_turn_cap:
            break
        concept = concepts.get(cid)
        if not concept:
            continue
        for _ in range(desired):
            if generated_count >= per_turn_cap:
                break
            ctx = build_generation_context(
                db=db,
                concept=concept,
                student_id=session.student_id,
                session_id=session.id,
                current_mastery=mastery_map.get(cid, concept.p_l0),
                previous_mistakes=mistake_notes_by_concept[cid],
                attempted_prompts=attempted_prompts_by_concept[cid],
            )
            new_q = generate_and_persist_question(
                db,
                ctx,
                settings=settings,
                approval_status="pending",
            )
            if new_q is not None:
                generated_count += 1
                attempted_prompts_by_concept[cid].append(new_q.prompt)
    return generated_count


def _serialize_question_with_selection(question: Question, selection: QuestionSelectionHistory) -> dict:
    return {
        "id": question.id,
        "code": question.code,
        "subject_id": question.subject_id,
        "subject_code": question.subject.code,
        "subject_name": question.subject.name,
        "topic_id": question.topic_id,
        "topic_name": question.topic.name,
        "concept_id": question.concept_id,
        "concept_code": question.concept.code,
        "concept_name": question.concept.name,
        "prompt": question.prompt,
        "difficulty": question.difficulty,
        "is_ai_generated": bool(question.is_ai_generated),
        "generation_source": question.generation_source or "seed",
        "generation_id": question.generation_id,
        "is_validated": bool(question.is_validated),
        "options": [
            {"id": opt.id, "label": opt.label, "text": opt.text}
            for opt in sorted(question.options, key=lambda o: o.label)
        ],
        "selection": {
            "step_number": selection.step_number,
            "strategy": selection.strategy,
            "predicted_p_correct": round(selection.predicted_p_correct, 4),
            "current_entropy": round(selection.current_entropy, 4),
            "expected_posterior_entropy": round(selection.expected_posterior_entropy, 4),
            "eig": round(selection.eig, 4),
            "mastery_at_selection": round(selection.mastery_at_selection, 4),
            "candidate_count": selection.candidate_count,
            "selection_reason": selection.selection_reason,
        },
    }


def _select_and_record_next_question(
    db: Session,
    session: AssessmentSession,
    allow_ai_generation: bool = False,
) -> tuple[dict | None, int, bool]:
    """Select highest-EIG approved question strictly inside the student's current subject cycle.

    Priority order:
      1. Only teacher-approved (approval_status='approved') active questions are eligible.
      2. Exclude every question already attempted in the current cycle for (student, subject)
         and every question already selected in the current session.
      3. If ALL eligible approved questions in the current cycle have been attempted,
         automatically advance current_cycle += 1 (preserving all historical attempts).
      4. Run the existing adaptive selector (EIG / BKT / response prediction) strictly
         within the remaining eligible pool.
    """
    used_rows = (
        db.query(QuestionSelectionHistory.question_id, QuestionSelectionHistory.concept_id)
        .filter(QuestionSelectionHistory.session_id == session.id)
        .all()
    )
    used_ids = {row[0] for row in used_rows}
    concept_counts: dict[int, int] = defaultdict(int)
    for _, cid in used_rows:
        concept_counts[cid] += 1

    if len(used_ids) >= session.max_questions:
        return None, 0, False

    mastery_records = ensure_student_mastery_records(
        db, session.student_id, subject_id=session.subject_id
    )
    mastery_map = {m.concept_id: m.mastery_probability for m in mastery_records}

    cycle_row = get_or_create_student_subject_cycle(
        db, session.student_id, session.subject_id, for_update=True
    )
    candidates = _load_candidate_questions(
        db, subject_id=session.subject_id, student_id=session.student_id
    )
    if not candidates:
        return None, 0, False

    attempted_in_cycle = {
        row[0]
        for row in db.query(QuestionCycleAttempt.question_id)
        .filter(
            QuestionCycleAttempt.student_id == session.student_id,
            QuestionCycleAttempt.subject_id == session.subject_id,
            QuestionCycleAttempt.cycle_number == cycle_row.current_cycle,
        )
        .all()
    }

    # Check if the student has exhausted ALL approved questions in the current cycle
    unattempted_in_cycle = [q for q in candidates if q.question_id not in attempted_in_cycle]
    cycle_advanced = False
    if not unattempted_in_cycle:
        cycle_row.current_cycle += 1
        cycle_row.started_at = datetime.now(timezone.utc)
        db.flush()
        attempted_in_cycle = set()
        cycle_advanced = True

    exclude_ids = attempted_in_cycle | used_ids

    # If the remaining unattempted questions in this cycle were all already shown in this
    # very session, check if rolling over to the next cycle makes sense only when all
    # candidates are exhausted for this cycle (handled above). Otherwise never repeat
    # inside the same session.
    decision = select_next_question(
        all_questions=candidates,
        used_question_ids=exclude_ids,
        mastery_by_concept=mastery_map,
        strategy=session.mode.value,
        concept_counts_in_session=concept_counts,
        subject_id=session.subject_id,
    )
    if decision is None:
        return None, 0, cycle_advanced

    step_number = len(used_ids) + 1
    history = QuestionSelectionHistory(
        session_id=session.id,
        student_id=session.student_id,
        question_id=decision.question.question_id,
        concept_id=decision.question.concept_id,
        step_number=step_number,
        strategy=decision.strategy,
        predicted_p_correct=decision.eig_details.p_correct,
        current_entropy=decision.eig_details.current_entropy,
        expected_posterior_entropy=decision.eig_details.expected_posterior_entropy,
        eig=decision.eig_details.eig,
        mastery_at_selection=decision.eig_details.mastery,
        candidate_count=decision.candidate_count,
        selection_reason=decision.selection_reason,
    )
    db.add(history)
    db.flush()

    question = (
        db.query(Question)
        .options(
            joinedload(Question.subject),
            joinedload(Question.topic),
            joinedload(Question.concept),
            joinedload(Question.options),
        )
        .filter(Question.id == decision.question.question_id)
        .one()
    )
    return _serialize_question_with_selection(question, history), 0, cycle_advanced


def _finalize_session(db: Session, session: AssessmentSession) -> None:
    session.status = SessionStatus.COMPLETED
    session.completed_at = datetime.now(timezone.utc)
    mastery = serialize_mastery_list(db, session.student_id, subject_id=session.subject_id)
    weak = sorted(
        [m for m in mastery if m["mastery_probability"] < 0.6],
        key=lambda m: m["mastery_probability"],
    )
    misconceptions = get_student_misconceptions(db, session.student_id, session_id=session.id)
    score_pct = (
        round((session.correct_count / session.total_questions) * 100.0, 1)
        if session.total_questions > 0
        else 0.0
    )
    session.summary_json = {
        "score_percent": score_pct,
        "weak_concept_codes": [m["concept_code"] for m in weak],
        "detected_misconception_codes": [m["code"] for m in misconceptions],
    }
    db.flush()


def get_pending_question(db: Session, session: AssessmentSession) -> dict | None:
    """Return the unanswered selected question for an in-progress session, if any."""
    answered_ids = {
        row[0]
        for row in db.query(StudentResponse.question_id)
        .filter(StudentResponse.session_id == session.id)
        .all()
    }
    pending = (
        db.query(QuestionSelectionHistory)
        .filter(
            QuestionSelectionHistory.session_id == session.id,
            ~QuestionSelectionHistory.question_id.in_(answered_ids) if answered_ids else True,
        )
        .order_by(QuestionSelectionHistory.step_number.desc())
        .first()
    )
    if pending is None:
        return None
    question = (
        db.query(Question)
        .options(
            joinedload(Question.subject),
            joinedload(Question.topic),
            joinedload(Question.concept),
            joinedload(Question.options),
        )
        .filter(Question.id == pending.question_id)
        .one()
    )
    return _serialize_question_with_selection(question, pending)


def _resolve_subject(
    db: Session,
    subject_id: int | None = None,
    subject_code: str | None = None,
) -> Subject:
    if subject_id is not None:
        subject = db.query(Subject).filter(Subject.id == subject_id, Subject.is_active.is_(True)).first()
    elif subject_code:
        subject = (
            db.query(Subject)
            .filter(Subject.code == subject_code.strip().upper(), Subject.is_active.is_(True))
            .first()
        )
    else:
        subject = (
            db.query(Subject)
            .filter(Subject.code == "MATH", Subject.is_active.is_(True))
            .first()
            or db.query(Subject).filter(Subject.is_active.is_(True)).order_by(Subject.display_order).first()
        )
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Requested subject not found.")
    return subject


def start_assessment(
    db: Session,
    student: Student,
    subject_id: int | None = None,
    subject_code: str | None = None,
    mode: str = "adaptive",
    max_questions: int = 12,
) -> dict:
    """Start a new assessment session strictly scoped to one subject."""
    subject = _resolve_subject(db, subject_id=subject_id, subject_code=subject_code)
    ensure_student_mastery_records(db, student.id, subject_id=subject.id)

    # Only abandon prior incomplete session in the SAME subject so students can hold active sessions per subject!
    previous_active = (
        db.query(AssessmentSession)
        .filter(
            AssessmentSession.student_id == student.id,
            AssessmentSession.subject_id == subject.id,
            AssessmentSession.status == SessionStatus.IN_PROGRESS,
        )
        .all()
    )
    for prev in previous_active:
        prev.status = SessionStatus.ABANDONED
        prev.completed_at = datetime.now(timezone.utc)

    active_questions_count = _approved_questions_base_query(db, subject.id, student.id).count()
    if active_questions_count == 0:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"No teacher-approved questions available for {subject.name}.",
        )

    effective_max = min(max_questions, active_questions_count)
    session = AssessmentSession(
        student_id=student.id,
        subject_id=subject.id,
        status=SessionStatus.IN_PROGRESS,
        mode=SelectionMode(mode),
        max_questions=effective_max,
        total_questions=0,
        correct_count=0,
    )
    db.add(session)
    db.flush()

    first_question, _, cycle_advanced = _select_and_record_next_question(db, session)
    if first_question is None:
        _finalize_session(db, session)
    db.commit()
    db.refresh(session)
    cycle_info = get_cycle_progress(db, student.id, subject.id)

    return {
        "id": session.id,
        "subject_id": subject.id,
        "subject_code": subject.code,
        "subject_name": subject.name,
        "status": session.status.value,
        "mode": session.mode.value,
        "max_questions": session.max_questions,
        "total_questions": session.total_questions,
        "correct_count": session.correct_count,
        "started_at": session.started_at,
        "completed_at": session.completed_at,
        "current_question": first_question,
        "mastery": serialize_mastery_list(db, student.id, subject_id=subject.id),
        "current_cycle": cycle_info["current_cycle"],
        "attempted_in_cycle": cycle_info["attempted_in_cycle"],
        "approved_pool_size": cycle_info["approved_pool_size"],
        "remaining_in_cycle": cycle_info["remaining_in_cycle"],
        "cycle_advanced": cycle_advanced,
    }


def submit_answer(
    db: Session,
    student: Student,
    session_id: int,
    question_id: int,
    selected_option_id: int,
    response_time_ms: int | None = None,
) -> dict:
    """Validate response, update ONLY that subject's concept mastery, and pick next question in same subject."""
    session = (
        db.query(AssessmentSession)
        .filter(AssessmentSession.id == session_id, AssessmentSession.student_id == student.id)
        .with_for_update()
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment session not found.")
    subject = db.query(Subject).filter(Subject.id == session.subject_id).one()
    if session.status != SessionStatus.IN_PROGRESS:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Assessment session is already {session.status.value}.",
        )

    existing_resp = (
        db.query(StudentResponse)
        .filter(StudentResponse.session_id == session.id, StudentResponse.question_id == question_id)
        .first()
    )
    if existing_resp:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This question has already been answered in the current assessment.",
        )

    selection = (
        db.query(QuestionSelectionHistory)
        .filter(
            QuestionSelectionHistory.session_id == session.id,
            QuestionSelectionHistory.question_id == question_id,
        )
        .first()
    )
    if not selection:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question was not assigned to this assessment session.",
        )

    question = (
        db.query(Question)
        .options(
            joinedload(Question.concept),
            joinedload(Question.options).joinedload(AnswerOption.misconception_tag),
        )
        .filter(Question.id == question_id)
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
    if question.subject_id != session.subject_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cross-subject question mismatch detected.",
        )

    selected_opt = next((o for o in question.options if o.id == selected_option_id), None)
    if not selected_opt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected option does not belong to this question.",
        )
    correct_opt = next((o for o in question.options if o.is_correct), None)
    if not correct_opt:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Question answer key is misconfigured.",
        )

    mastery_row = (
        db.query(StudentMastery)
        .filter(
            StudentMastery.student_id == student.id,
            StudentMastery.concept_id == question.concept_id,
        )
        .with_for_update()
        .first()
    )
    if not mastery_row:
        mastery_row = StudentMastery(
            student_id=student.id,
            concept_id=question.concept_id,
            mastery_probability=question.concept.p_l0,
            attempts_count=0,
            correct_count=0,
        )
        db.add(mastery_row)
        db.flush()

    bkt_result = update_mastery(
        prior_mastery=mastery_row.mastery_probability,
        is_correct=selected_opt.is_correct,
        p_transition=question.concept.p_t,
        p_guess=question.p_guess,
        p_slip=question.p_slip,
    )

    misc_tag = selected_opt.misconception_tag if not selected_opt.is_correct else None
    response = StudentResponse(
        session_id=session.id,
        student_id=student.id,
        question_id=question.id,
        selected_option_id=selected_opt.id,
        is_correct=selected_opt.is_correct,
        prior_mastery=bkt_result.prior_mastery,
        posterior_mastery=bkt_result.posterior_mastery,
        next_mastery=bkt_result.next_mastery,
        predicted_p_correct=bkt_result.predicted_p_correct,
        misconception_tag_id=misc_tag.id if misc_tag else None,
        response_time_ms=response_time_ms,
    )
    db.add(response)

    # Record question-cycle attempt (enforced unique per student, subject, cycle, question)
    cycle_row = get_or_create_student_subject_cycle(
        db, student.id, session.subject_id, for_update=True
    )
    existing_cycle_attempt = (
        db.query(QuestionCycleAttempt)
        .filter(
            QuestionCycleAttempt.student_id == student.id,
            QuestionCycleAttempt.subject_id == session.subject_id,
            QuestionCycleAttempt.cycle_number == cycle_row.current_cycle,
            QuestionCycleAttempt.question_id == question.id,
        )
        .first()
    )
    if existing_cycle_attempt is None:
        db.add(
            QuestionCycleAttempt(
                student_id=student.id,
                subject_id=session.subject_id,
                question_id=question.id,
                session_id=session.id,
                selected_option_id=selected_opt.id,
                cycle_number=cycle_row.current_cycle,
                attempt_status="attempted",
                is_correct=selected_opt.is_correct,
            )
        )

    mastery_row.mastery_probability = bkt_result.next_mastery
    mastery_row.attempts_count += 1
    if selected_opt.is_correct:
        mastery_row.correct_count += 1

    session.total_questions += 1
    if selected_opt.is_correct:
        session.correct_count += 1
    db.flush()

    misconceptions = get_student_misconceptions(db, student.id, session_id=session.id)
    misc_note: str | None = None
    if misc_tag:
        matching = next((m for m in misconceptions if m["code"] == misc_tag.code), None)
        if matching:
            misc_note = matching["interpretation"]

    next_question: dict | None = None
    ai_generated_now = 0
    cycle_advanced = False
    if session.total_questions < session.max_questions:
        next_question, ai_generated_now, cycle_advanced = _select_and_record_next_question(db, session)

    if next_question is None:
        _finalize_session(db, session)

    db.commit()
    db.refresh(session)
    cycle_info = get_cycle_progress(db, student.id, session.subject_id)

    return {
        "session_id": session.id,
        "subject_id": session.subject_id,
        "subject_name": subject.name,
        "session_status": session.status.value,
        "questions_answered": session.total_questions,
        "max_questions": session.max_questions,
        "correct_count": session.correct_count,
        "feedback": {
            "question_id": question.id,
            "is_correct": selected_opt.is_correct,
            "correct_option_id": correct_opt.id,
            "correct_option_label": correct_opt.label,
            "correct_option_text": correct_opt.text,
            "selected_option_feedback": selected_opt.feedback
            or ("Correct!" if selected_opt.is_correct else "Review the explanation carefully."),
            "explanation": question.explanation,
            "possible_misconception_code": misc_tag.code if misc_tag else None,
            "possible_misconception_name": misc_tag.name if misc_tag else None,
            "misconception_note": misc_note,
            "prior_mastery": round(bkt_result.prior_mastery, 4),
            "posterior_mastery": round(bkt_result.posterior_mastery, 4),
            "next_mastery": round(bkt_result.next_mastery, 4),
            "predicted_p_correct": round(bkt_result.predicted_p_correct, 4),
        },
        "mastery": serialize_mastery_list(db, student.id, subject_id=session.subject_id),
        "next_question": next_question,
        "misconceptions": misconceptions,
        "ai_questions_generated_this_step": ai_generated_now,
        "ai_generation_enabled": get_settings().ai_generation_ready,
        "current_cycle": cycle_info["current_cycle"],
        "attempted_in_cycle": cycle_info["attempted_in_cycle"],
        "approved_pool_size": cycle_info["approved_pool_size"],
        "remaining_in_cycle": cycle_info["remaining_in_cycle"],
        "cycle_advanced": cycle_advanced,
    }


def get_assessment_summary(db: Session, session: AssessmentSession) -> dict:
    """Build complete diagnostic summary for an assessment session (subject-scoped mastery)."""
    subject = db.query(Subject).filter(Subject.id == session.subject_id).one()
    mastery = serialize_mastery_list(db, session.student_id, subject_id=session.subject_id)
    weak = sorted(
        [m for m in mastery if m["mastery_probability"] < 0.6],
        key=lambda m: m["mastery_probability"],
    )
    strong = sorted(
        [m for m in mastery if m["mastery_probability"] >= 0.75],
        key=lambda m: -m["mastery_probability"],
    )
    misconceptions = get_student_misconceptions(db, session.student_id, session_id=session.id)

    history_rows = (
        db.query(QuestionSelectionHistory)
        .options(
            joinedload(QuestionSelectionHistory.question),
            joinedload(QuestionSelectionHistory.concept),
        )
        .filter(QuestionSelectionHistory.session_id == session.id)
        .order_by(QuestionSelectionHistory.step_number)
        .all()
    )
    resp_by_q = {
        r.question_id: r
        for r in db.query(StudentResponse).filter(StudentResponse.session_id == session.id).all()
    }

    selection_history = []
    for h in history_rows:
        resp = resp_by_q.get(h.question_id)
        selection_history.append(
            {
                "step_number": h.step_number,
                "question_code": h.question.code,
                "question_prompt": h.question.prompt,
                "concept_name": h.concept.name,
                "difficulty": h.question.difficulty,
                "strategy": h.strategy,
                "eig": round(h.eig, 4),
                "current_entropy": round(h.current_entropy, 4),
                "expected_posterior_entropy": round(h.expected_posterior_entropy, 4),
                "predicted_p_correct": round(h.predicted_p_correct, 4),
                "mastery_at_selection": round(h.mastery_at_selection, 4),
                "is_correct": resp.is_correct if resp else None,
                "mastery_after": round(resp.next_mastery, 4) if resp else None,
                "selection_reason": h.selection_reason,
                "is_ai_generated": bool(h.question.is_ai_generated),
                "generation_source": h.question.generation_source or "seed",
            }
        )

    score_pct = (
        round((session.correct_count / session.total_questions) * 100.0, 1)
        if session.total_questions > 0
        else 0.0
    )

    return {
        "id": session.id,
        "subject_id": subject.id,
        "subject_code": subject.code,
        "subject_name": subject.name,
        "status": session.status.value,
        "mode": session.mode.value,
        "max_questions": session.max_questions,
        "total_questions": session.total_questions,
        "correct_count": session.correct_count,
        "score_percent": score_pct,
        "started_at": session.started_at,
        "completed_at": session.completed_at,
        "mastery": mastery,
        "weak_concepts": weak,
        "strong_concepts": strong,
        "misconceptions": misconceptions,
        "selection_history": selection_history,
    }


def load_simulation_domain_from_db(
    db: Session,
    subject_id: int | None = None,
) -> tuple[list[SimulatedConcept], list[SimulatedQuestion]] | None:
    """Convert live DB question bank (all or one subject) into simulation dataclasses."""
    c_query = db.query(Concept).order_by(Concept.subject_id, Concept.display_order, Concept.id)
    q_query = (
        db.query(Question)
        .options(
            joinedload(Question.concept),
            joinedload(Question.options).joinedload(AnswerOption.misconception_tag),
        )
        .filter(Question.is_active.is_(True), Question.approval_status == "approved")
        .order_by(Question.id)
    )
    if subject_id is not None:
        c_query = c_query.filter(Concept.subject_id == subject_id)
        q_query = q_query.filter(Question.subject_id == subject_id)
    else:
        # Default simulation uses MATH so default max_questions=18 stays fast and consistent
        math = db.query(Subject).filter_by(code="MATH").first()
        if math:
            c_query = c_query.filter(Concept.subject_id == math.id)
            q_query = q_query.filter(Question.subject_id == math.id)

    concepts = c_query.all()
    questions = q_query.all()
    if not concepts or not questions:
        return None

    misc_codes_by_concept: dict[int, set[str]] = defaultdict(set)
    sim_questions: list[SimulatedQuestion] = []
    for q in questions:
        distractors = sorted(
            {
                opt.misconception_tag.code
                for opt in q.options
                if (not opt.is_correct) and opt.misconception_tag is not None
            }
        )
        misc_codes_by_concept[q.concept_id].update(distractors)
        sim_questions.append(
            SimulatedQuestion(
                question_id=q.id,
                code=q.code,
                concept_id=q.concept_id,
                concept_name=q.concept.name,
                difficulty=q.difficulty,
                p_guess=q.p_guess,
                p_slip=q.p_slip,
                p_transition=q.concept.p_t,
                distractor_misconceptions=tuple(distractors),
            )
        )

    sim_concepts = [
        SimulatedConcept(
            concept_id=c.id,
            name=c.name,
            p_l0=c.p_l0,
            p_t=c.p_t,
            p_g=c.p_g,
            p_s=c.p_s,
            misconception_codes=tuple(sorted(misc_codes_by_concept[c.id])),
        )
        for c in concepts
    ]
    return sim_concepts, sim_questions
