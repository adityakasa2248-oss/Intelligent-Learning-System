"""Public + personalized curriculum Syllabus endpoint (Grades 5–10, all 5 subjects)."""

from collections import defaultdict

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_optional_user
from app.database.session import get_db
from app.intelligence.bkt import classify_mastery_level
from app.models.assessment import StudentMastery
from app.models.curriculum import Concept, MisconceptionTag, Question, Subject, Topic
from app.models.user import User, UserRole

router = APIRouter(prefix="/syllabus", tags=["Syllabus"])

GRADE_BANDS = [5, 6, 7, 8, 9, 10]


@router.get("")
def get_syllabus(
    subject_code: str | None = Query(default=None, description="Filter by subject code (e.g., CS, MATH, SCI, ENG, SOC)"),
    grade: int | None = Query(default=None, ge=5, le=10, description="Filter question counts to a specific grade (5–10)"),
    search: str | None = Query(default=None, max_length=120, description="Search subject, topic, or concept names/descriptions"),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict:
    """Return full Grades 5–10 syllabus across all active subjects.

    Publicly accessible for visitors, and enriched with live BKT mastery estimates
    when requested by an authenticated student.
    """
    subject_query = (
        db.query(Subject)
        .options(joinedload(Subject.topics).joinedload(Topic.concepts))
        .filter(Subject.is_active.is_(True))
        .order_by(Subject.display_order, Subject.id)
    )
    if subject_code:
        subject_query = subject_query.filter(Subject.code == subject_code.strip().upper())
    subjects = subject_query.all()

    # Load approved question counts (by concept, source, grade)
    q_rows = (
        db.query(
            Question.subject_id,
            Question.concept_id,
            Question.grade_level,
            Question.generation_source,
            Question.difficulty,
        )
        .filter(Question.is_active.is_(True), Question.approval_status == "approved")
        .all()
    )

    # Misconception tag counts per concept
    misc_counts: dict[int, int] = defaultdict(int)
    for (cid,) in db.query(MisconceptionTag.concept_id).all():
        misc_counts[cid] += 1

    # Aggregate question metadata
    subj_grade_counts: dict[int, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    concept_total: dict[int, int] = defaultdict(int)
    concept_pdf: dict[int, int] = defaultdict(int)
    concept_seed: dict[int, int] = defaultdict(int)
    concept_grades: dict[int, set[int]] = defaultdict(set)
    concept_grade_counts: dict[int, dict[int, int]] = defaultdict(lambda: defaultdict(int))

    overall_total_q = 0
    overall_pdf_q = 0
    overall_grade_counts: dict[int, int] = defaultdict(int)

    for sid, cid, gl, src, diff in q_rows:
        inferred_grade = gl if gl is not None else {1: 6, 2: 8, 3: 10}.get(diff, 7)
        overall_total_q += 1
        if src == "pdf_reference":
            overall_pdf_q += 1
        if inferred_grade in GRADE_BANDS:
            overall_grade_counts[inferred_grade] += 1
            subj_grade_counts[sid][inferred_grade] += 1
            concept_grades[cid].add(inferred_grade)
            concept_grade_counts[cid][inferred_grade] += 1

        if grade is not None and inferred_grade != grade:
            continue

        concept_total[cid] += 1
        if src == "pdf_reference":
            concept_pdf[cid] += 1
        elif src == "seed":
            concept_seed[cid] += 1

    # Student mastery overlay (if logged in as student)
    mastery_map: dict[int, StudentMastery] = {}
    is_student = bool(
        current_user and current_user.role == UserRole.STUDENT and current_user.student_profile
    )
    if is_student:
        records = (
            db.query(StudentMastery)
            .filter(StudentMastery.student_id == current_user.student_profile.id)
            .all()
        )
        mastery_map = {r.concept_id: r for r in records}

    search_term = (search or "").strip().lower()
    serialized_subjects: list[dict] = []
    total_topics = 0
    total_concepts = 0

    for subj in subjects:
        subj_matches = not search_term or (
            search_term in subj.name.lower()
            or search_term in subj.description.lower()
            or search_term in subj.code.lower()
        )
        topic_list: list[dict] = []
        subj_total_q = 0
        subj_pdf_q = 0
        subj_mastery_vals: list[float] = []

        for topic in sorted(subj.topics, key=lambda t: (t.display_order, t.id)):
            topic_matches = subj_matches or (
                search_term in topic.name.lower() or search_term in topic.description.lower()
            )
            concept_list: list[dict] = []
            topic_total_q = 0
            topic_pdf_q = 0
            topic_mastery_vals: list[float] = []

            for concept in sorted(topic.concepts, key=lambda c: (c.display_order, c.id)):
                c_matches = topic_matches or (
                    search_term in concept.name.lower()
                    or search_term in concept.description.lower()
                    or search_term in concept.code.lower()
                )
                if not c_matches:
                    continue
                if grade is not None and concept_total[concept.id] == 0:
                    continue

                m_rec = mastery_map.get(concept.id)
                mastery_prob = round(float(m_rec.mastery_probability), 4) if m_rec else None
                mastery_level = classify_mastery_level(mastery_prob) if mastery_prob is not None else None
                attempts = int(m_rec.attempts_count) if m_rec else 0

                if mastery_prob is not None:
                    topic_mastery_vals.append(mastery_prob)
                    subj_mastery_vals.append(mastery_prob)

                q_cnt = concept_total[concept.id]
                p_cnt = concept_pdf[concept.id]
                topic_total_q += q_cnt
                topic_pdf_q += p_cnt

                concept_list.append(
                    {
                        "id": concept.id,
                        "code": concept.code,
                        "name": concept.name,
                        "description": concept.description,
                        "questions_count": q_cnt,
                        "pdf_questions_count": p_cnt,
                        "seed_questions_count": concept_seed[concept.id],
                        "misconceptions_count": misc_counts[concept.id],
                        "grades": sorted(concept_grades[concept.id]),
                        "grade_counts": {str(g): concept_grade_counts[concept.id][g] for g in GRADE_BANDS if concept_grade_counts[concept.id][g] > 0},
                        "mastery_probability": mastery_prob,
                        "mastery_level": mastery_level,
                        "attempts_count": attempts,
                    }
                )

            if not concept_list:
                continue

            total_topics += 1
            total_concepts += len(concept_list)
            subj_total_q += topic_total_q
            subj_pdf_q += topic_pdf_q

            topic_list.append(
                {
                    "id": topic.id,
                    "code": topic.code,
                    "name": topic.name,
                    "description": topic.description,
                    "questions_count": topic_total_q,
                    "pdf_questions_count": topic_pdf_q,
                    "average_mastery": (
                        round(sum(topic_mastery_vals) / len(topic_mastery_vals), 4)
                        if topic_mastery_vals
                        else None
                    ),
                    "concepts": concept_list,
                }
            )

        if search_term or grade is not None:
            if not topic_list:
                continue

        serialized_subjects.append(
            {
                "id": subj.id,
                "code": subj.code,
                "name": subj.name,
                "description": subj.description,
                "accent_color": subj.accent_color,
                "topics_count": len(topic_list),
                "concepts_count": sum(len(t["concepts"]) for t in topic_list),
                "questions_count": subj_total_q,
                "pdf_questions_count": subj_pdf_q,
                "grade_counts": {str(g): subj_grade_counts[subj.id][g] for g in GRADE_BANDS},
                "average_mastery": (
                    round(sum(subj_mastery_vals) / len(subj_mastery_vals), 4)
                    if subj_mastery_vals
                    else None
                ),
                "topics": topic_list,
            }
        )

    return {
        "summary": {
            "subjects_count": len(serialized_subjects),
            "topics_count": total_topics,
            "concepts_count": total_concepts,
            "total_approved_questions": overall_total_q,
            "total_pdf_questions": overall_pdf_q,
            "grades": GRADE_BANDS,
            "grade_counts": {str(g): overall_grade_counts[g] for g in GRADE_BANDS},
            "personalized": is_student,
        },
        "subjects": serialized_subjects,
    }
