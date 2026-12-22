"""Idempotent, deduplicating importer for all 5 uploaded subject MCQ bank PDFs.

Imports 542 questions across Computer Science, English, Mathematics, Science, and Social Studies
into the existing PostgreSQL `questions` and `answer_options` tables with:
  - unique question code (`PDF_{SUBJ}_{QNUM:03d}`)
  - `subject_id`, `topic_id`, `concept_id` mapped to existing curriculum hierarchy
  - `difficulty` derived from grade band (Grades 5–6 -> 1, 7–8 -> 2, 9–10 -> 3)
  - `source_reference` citing exact PDF title, grade, and question number
  - `generation_source = "pdf_reference"`
  - `approval_status = "approved"` (official PDF answer key verified) — teachers can toggle anytime
  - strict duplicate & near-duplicate filtering via SHA-256 prompt_hash + Jaccard similarity

Usage (from backend/):
    python -m app.database.import_pdf_banks
"""

import argparse
import sys
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.database.pdf_banks import cs_bank, eng_bank, math_bank, sci_bank, soc_bank
from app.database.session import SessionLocal
from app.models.curriculum import AnswerOption, Concept, MisconceptionTag, Question, Subject
from app.services.ai_question_generator import (
    compute_calibrated_item_params,
    compute_prompt_hash,
    jaccard_similarity,
)

ALL_BANKS = [cs_bank, eng_bank, math_bank, sci_bank, soc_bank]


def _grade_to_difficulty(grade: int) -> int:
    if grade <= 6:
        return 1
    if grade <= 8:
        return 2
    return 3


def import_all_pdf_banks(db: Session, approval_status: str = "approved") -> dict[str, int]:
    """Import all 5 uploaded reference PDF banks idempotently with deduplication."""
    stats = {"inserted": 0, "skipped_existing_code": 0, "skipped_duplicate": 0}

    concepts = {c.code: c for c in db.query(Concept).all()}
    subjects = {s.code: s for s in db.query(Subject).all()}
    default_misc_by_concept: dict[int, int] = {}
    for tag in db.query(MisconceptionTag).order_by(MisconceptionTag.id).all():
        default_misc_by_concept.setdefault(tag.concept_id, tag.id)

    prompts_by_subject: dict[int, list[str]] = {}
    hashes_by_subject: dict[int, set[str]] = {}
    existing_codes: set[str] = set()
    for code, sid, prompt, phash in db.query(
        Question.code, Question.subject_id, Question.prompt, Question.prompt_hash
    ).all():
        existing_codes.add(code)
        prompts_by_subject.setdefault(sid, []).append(prompt)
        hashes_by_subject.setdefault(sid, set()).add(phash or compute_prompt_hash(prompt))

    now = datetime.now(timezone.utc)

    for bank in ALL_BANKS:
        subj = subjects.get(bank.SUBJECT_CODE)
        if not subj:
            raise RuntimeError(f"Subject {bank.SUBJECT_CODE} not found. Run seed first.")

        subj_prompts = prompts_by_subject.setdefault(subj.id, [])
        subj_hashes = hashes_by_subject.setdefault(subj.id, set())
        subj_inserted = 0
        subj_dups = 0

        for row in bank.QUESTIONS:
            q_num, grade, concept_code, prompt, opt_a, opt_b, opt_c, opt_d, ans = row
            q_code = f"PDF_{bank.SUBJECT_CODE}_{q_num:03d}"
            if q_code in existing_codes:
                stats["skipped_existing_code"] += 1
                continue

            p_hash = compute_prompt_hash(prompt)
            is_dup = p_hash in subj_hashes
            if not is_dup:
                for prev in subj_prompts:
                    if jaccard_similarity(prompt, prev) >= 0.80:
                        is_dup = True
                        break
            if is_dup:
                stats["skipped_duplicate"] += 1
                subj_dups += 1
                continue

            concept = concepts.get(concept_code)
            if not concept:
                raise RuntimeError(f"Unknown concept code {concept_code} in {q_code}")

            difficulty = _grade_to_difficulty(grade)
            p_guess, p_slip = compute_calibrated_item_params(difficulty)
            options_list = [("A", opt_a), ("B", opt_b), ("C", opt_c), ("D", opt_d)]
            ans_upper = ans.strip().upper()
            correct_text = dict(options_list)[ans_upper]
            source_ref = f"{bank.SOURCE_NAME} | Grade {grade} | Q{q_num}"

            explanation = (
                f"Correct answer: ({ans_upper}) {correct_text}. "
                f"Concept: {concept.name} (Grade {grade}, {subj.name}). "
                f"Source: {bank.SOURCE_NAME} Q{q_num}."
            )

            question = Question(
                code=q_code,
                subject_id=subj.id,
                topic_id=concept.topic_id,
                concept_id=concept.id,
                prompt=prompt.strip(),
                difficulty=difficulty,
                grade_level=grade,
                p_guess=p_guess,
                p_slip=p_slip,
                explanation=explanation,
                is_active=True,
                is_ai_generated=False,
                generation_source="pdf_reference",
                generation_id=f"pdf_{bank.SUBJECT_CODE.lower()}_{q_num:03d}",
                generation_model=None,
                generated_for_student_id=None,
                generated_for_session_id=None,
                generated_at=now,
                is_validated=True,
                prompt_hash=p_hash,
                source_reference=source_ref,
                approval_status=approval_status,
                approved_at=now if approval_status == "approved" else None,
            )
            db.add(question)
            db.flush()

            misc_id = default_misc_by_concept.get(concept.id)
            for label, text in options_list:
                is_correct = label == ans_upper
                db.add(
                    AnswerOption(
                        question_id=question.id,
                        label=label,
                        text=text.strip(),
                        is_correct=is_correct,
                        misconception_tag_id=None if is_correct else misc_id,
                        feedback=(
                            f"Correct! ({label}) {text.strip()}"
                            if is_correct
                            else f"Review {concept.name}: ({ans_upper}) {correct_text} is correct."
                        ),
                    )
                )

            existing_codes.add(q_code)
            subj_prompts.append(prompt)
            subj_hashes.add(p_hash)
            stats["inserted"] += 1
            subj_inserted += 1

        db.commit()
        print(
            f"[IMPORTED] {subj.name:18s} | added={subj_inserted:3d} | skipped_dup={subj_dups:2d}",
            flush=True,
        )

    total_db = db.query(Question).count()
    print(f"\nPDF import complete: {stats} | Total questions in PostgreSQL: {total_db}")
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--status", default="approved", choices=["approved", "pending"])
    args = parser.parse_args()
    session = SessionLocal()
    try:
        import_all_pdf_banks(session, approval_status=args.status)
    finally:
        session.close()
    sys.exit(0)
