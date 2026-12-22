"""Batch-generate 100+ validated Gemini questions across all 5 subjects & 19 concepts.

Stores generated items into the existing PostgreSQL `questions` and `answer_options` tables
with `is_ai_generated=True`, `generation_source='gemini_batch'`, `generated_for_student_id=None`
so every student benefits from a large, diverse, verified bank even offline.

Usage (from backend/):
    python -m app.database.generate_batch_questions --per-concept 6
"""

import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from uuid import uuid4

import httpx
from sqlalchemy.orm import joinedload

from app.config import get_settings
from app.database.session import SessionLocal
from app.models.curriculum import AnswerOption, Concept, MisconceptionTag, Question
from app.services.ai_question_generator import (
    GenerationContext,
    _call_openai_chat_completions,
    compute_prompt_hash,
    validate_generated_question,
)

DIFFICULTY_CYCLE = [1, 1, 2, 2, 3, 3]


def _build_batch_context(
    concept: Concept,
    tags: list[MisconceptionTag],
    difficulty: int,
    avoid_prompts: list[str],
    variant_index: int,
) -> GenerationContext:
    style_hints = [
        "Use a short, direct conceptual check.",
        "Use a practical real-world word scenario.",
        "Test distinguishing the correct rule from a common misconception.",
        "Use a numeric/structural comparison or reverse-reasoning prompt.",
        "Use a multi-step application problem.",
        "Use an error-analysis or 'which statement is accurate' prompt.",
    ]
    style = style_hints[(variant_index - 1) % len(style_hints)]
    learning_objectives = [
        f"Demonstrate conceptual mastery of {concept.name} within {concept.topic.name}.",
        f"Question style requirement: {style}",
    ] + [f"Avoid misconception: {t.name}" for t in tags[:3]]

    return GenerationContext(
        subject_id=concept.subject_id,
        subject_name=concept.subject.name,
        topic_id=concept.topic_id,
        topic_name=concept.topic.name,
        concept_id=concept.id,
        concept_code=concept.code,
        concept_name=concept.name,
        concept_description=concept.description,
        learning_objectives=learning_objectives,
        current_mastery=0.35 if difficulty == 1 else (0.55 if difficulty == 2 else 0.75),
        target_difficulty=difficulty,
        student_id=0,
        session_id=0,
        previous_mistakes=[],
        attempted_prompts=avoid_prompts,
        available_misconceptions=[
            {"code": t.code, "name": t.name, "description": t.description} for t in tags
        ],
    )


def _fetch_one_raw(ctx: GenerationContext) -> dict | None:
    """Thread-safe Gemini API call (no DB access inside worker threads)."""
    settings = get_settings()
    with httpx.Client(timeout=20.0) as client:
        for attempt in range(2):
            raw = _call_openai_chat_completions(ctx, settings, http_client=client)
            if raw is not None:
                return raw
            time.sleep(0.6 * (attempt + 1))
    return None


def generate_batch(per_concept: int = 6, max_workers: int = 4) -> dict[str, int]:
    get_settings.cache_clear()
    settings = get_settings()
    if not settings.ai_generation_ready:
        raise RuntimeError("AI provider API key is not configured in backend/.env.")

    db = SessionLocal()
    stats = {"target": 0, "inserted": 0, "rejected": 0, "failed": 0}
    try:
        concepts = (
            db.query(Concept)
            .options(joinedload(Concept.subject), joinedload(Concept.topic))
            .order_by(Concept.subject_id, Concept.display_order, Concept.id)
            .all()
        )
        tags_by_cid: dict[int, list[MisconceptionTag]] = {}
        for t in db.query(MisconceptionTag).order_by(MisconceptionTag.id).all():
            tags_by_cid.setdefault(t.concept_id, []).append(t)

        prompts_by_cid: dict[int, list[str]] = {}
        hashes_by_cid: dict[int, set[str]] = {}
        for cid, prompt, phash in db.query(Question.concept_id, Question.prompt, Question.prompt_hash).all():
            prompts_by_cid.setdefault(cid, []).append(prompt)
            hashes_by_cid.setdefault(cid, set()).add(phash or compute_prompt_hash(prompt))

        for concept in concepts:
            existing_batch_count = (
                db.query(Question)
                .filter(
                    Question.concept_id == concept.id,
                    Question.generation_source == "gemini_batch",
                )
                .count()
            )
            need = max(0, per_concept - existing_batch_count)
            if need == 0:
                print(f"[SKIP] {concept.subject.name} / {concept.code}: already has {existing_batch_count} batch questions")
                continue

            stats["target"] += need
            tags = tags_by_cid.get(concept.id, [])
            valid_tag_map = {t.code: t for t in tags}
            c_inserted = 0

            # Allow up to 2 rounds if any generated items fail validation/uniqueness
            for round_num in range(1, 4):
                still_need = need - c_inserted
                if still_need <= 0:
                    break
                avoid_snapshot = list(prompts_by_cid.get(concept.id, []))
                contexts = [
                    _build_batch_context(
                        concept=concept,
                        tags=tags,
                        difficulty=DIFFICULTY_CYCLE[(existing_batch_count + c_inserted + i) % len(DIFFICULTY_CYCLE)],
                        avoid_prompts=avoid_snapshot[-18:],
                        variant_index=existing_batch_count + c_inserted + i + 1 + (round_num - 1) * 3,
                    )
                    for i in range(still_need)
                ]

                with ThreadPoolExecutor(max_workers=min(max_workers, len(contexts))) as pool:
                    futures = {pool.submit(_fetch_one_raw, ctx): ctx for ctx in contexts}
                    for fut in as_completed(futures):
                        ctx = futures[fut]
                        raw = fut.result()
                        if raw is None:
                            stats["failed"] += 1
                            continue

                        res = validate_generated_question(
                            raw=raw,
                            context=ctx,
                            existing_prompts=prompts_by_cid.setdefault(concept.id, []),
                            existing_hashes=hashes_by_cid.setdefault(concept.id, set()),
                            similarity_threshold=0.62,
                        )
                        if not res.is_valid or not res.normalized_payload:
                            stats["rejected"] += 1
                            continue

                        payload = res.normalized_payload
                        q = Question(
                            code=f"GB_{uuid4().hex[:8].upper()}",
                            subject_id=payload["subject_id"],
                            topic_id=payload["topic_id"],
                            concept_id=payload["concept_id"],
                            prompt=payload["prompt"],
                            difficulty=payload["difficulty"],
                            p_guess=payload["p_guess"],
                            p_slip=payload["p_slip"],
                            explanation=payload["explanation"],
                            is_active=True,
                            is_ai_generated=True,
                            generation_source="gemini_batch",
                            generation_id=f"gbatch_{concept.code}_{uuid4().hex[:10]}",
                            generation_model=settings.active_ai_model,
                            generated_for_student_id=None,
                            generated_for_session_id=None,
                            generated_at=datetime.now(timezone.utc),
                            is_validated=True,
                            prompt_hash=res.prompt_hash,
                        )
                        db.add(q)
                        db.flush()
                        for opt in payload["options"]:
                            tag = valid_tag_map.get(opt["misconception_code"]) if opt["misconception_code"] else None
                            db.add(
                                AnswerOption(
                                    question_id=q.id,
                                    label=opt["label"],
                                    text=opt["text"],
                                    is_correct=opt["is_correct"],
                                    misconception_tag_id=tag.id if tag else None,
                                    feedback=opt["feedback"],
                                )
                            )
                        db.commit()
                        prompts_by_cid[concept.id].append(payload["prompt"])
                        hashes_by_cid[concept.id].add(res.prompt_hash)
                        c_inserted += 1
                        stats["inserted"] += 1

            print(
                f"[DONE] {concept.subject.name:16s} | {concept.code:13s} | "
                f"added {c_inserted}/{need} validated question(s)",
                flush=True,
            )

        total_now = db.query(Question).count()
        print(f"\nBatch complete: {stats} | Total questions in PostgreSQL: {total_now}")
        return stats
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--per-concept", type=int, default=6)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    generate_batch(per_concept=args.per_concept, max_workers=args.workers)
    sys.exit(0)
