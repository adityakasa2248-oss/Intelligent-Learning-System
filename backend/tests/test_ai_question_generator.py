"""Unit tests for OpenAI-powered adaptive question generation & 7-point validator."""

import json

import httpx
import pytest

from app.config import Settings
from app.services.ai_question_generator import (
    GenerationContext,
    compute_prompt_hash,
    compute_target_difficulty,
    determine_weak_concept_targets,
    jaccard_similarity,
    validate_generated_question,
)


def _sample_context() -> GenerationContext:
    return GenerationContext(
        subject_id=1,
        subject_name="Mathematics",
        topic_id=1,
        topic_name="Fractions",
        concept_id=1,
        concept_code="FRAC_ADD",
        concept_name="Fraction Addition",
        concept_description="Adding fractions with unlike denominators using equivalent fractions.",
        learning_objectives=["Find common denominators before adding fractions."],
        current_mastery=0.35,
        target_difficulty=1,
        student_id=10,
        session_id=20,
        previous_mistakes=["What is 1/2 + 1/3?"],
        attempted_prompts=["What is 1/2 + 1/3?"],
        available_misconceptions=[
            {"code": "FA_ADD_NUM_DEN", "name": "Adds numerators and denominators directly", "description": ""},
            {"code": "FA_NO_SCALE_NUM", "name": "Does not scale numerators", "description": ""},
        ],
    )


def _valid_raw_question() -> dict:
    return {
        "subject_id": 1,
        "topic_id": 1,
        "concept_id": 1,
        "prompt": "Compute the sum of 2/5 + 1/3 by converting to a common denominator.",
        "difficulty": 1,
        "p_guess": 0.18,
        "p_slip": 0.08,
        "explanation": "Common denominator 15 gives 6/15 + 5/15 = 11/15.",
        "options": [
            {"label": "A", "text": "11/15", "is_correct": True, "misconception_code": None, "feedback": "Correct!"},
            {"label": "B", "text": "3/8", "is_correct": False, "misconception_code": "FA_ADD_NUM_DEN", "feedback": "Do not add tops and bottoms."},
            {"label": "C", "text": "3/15", "is_correct": False, "misconception_code": "FA_NO_SCALE_NUM", "feedback": "Scale both numerators."},
            {"label": "D", "text": "2/15", "is_correct": False, "misconception_code": None, "feedback": "That is the product."},
        ],
    }


def test_valid_generated_question_passes_all_checks():
    ctx = _sample_context()
    res = validate_generated_question(
        _valid_raw_question(),
        ctx,
        existing_prompts=ctx.attempted_prompts,
        existing_hashes={compute_prompt_hash(p) for p in ctx.attempted_prompts},
    )
    assert res.is_valid is True
    assert res.normalized_payload is not None
    assert res.prompt_hash is not None


def test_rejects_invented_concept_or_subject_id():
    ctx = _sample_context()
    raw = _valid_raw_question()
    raw["concept_id"] = 999
    res = validate_generated_question(raw, ctx, [], set())
    assert res.is_valid is False
    assert any("concept_id" in e for e in res.errors)


def test_rejects_mathematically_incorrect_answer():
    ctx = _sample_context()
    raw = _valid_raw_question()
    # Mark wrong fraction 3/8 as correct for 2/5 + 1/3
    raw["options"][0]["is_correct"] = False
    raw["options"][1]["is_correct"] = True
    res = validate_generated_question(raw, ctx, [], set())
    assert res.is_valid is False
    assert any("Incorrect math answer" in e for e in res.errors)


def test_rejects_exact_and_near_duplicate_prompts():
    ctx = _sample_context()
    raw = _valid_raw_question()
    exact_hash = compute_prompt_hash(raw["prompt"])
    res_exact = validate_generated_question(raw, ctx, [raw["prompt"]], {exact_hash})
    assert res_exact.is_valid is False

    paraphrase = "Compute the sum of 2/5 + 1/3 by converting to a common denominator please."
    assert jaccard_similarity(raw["prompt"], paraphrase) > 0.72
    res_near = validate_generated_question(raw, ctx, [paraphrase], set(), similarity_threshold=0.72)
    assert res_near.is_valid is False
    assert any("Near-duplicate" in e for e in res_near.errors)


def test_rejects_bad_explanation_and_difficulty_mismatch():
    ctx = _sample_context()
    raw = _valid_raw_question()
    raw["explanation"] = "Too short"
    raw["difficulty"] = 3  # diverges from target 1 by > 1
    res = validate_generated_question(raw, ctx, [], set())
    assert res.is_valid is False
    assert any("Explanation" in e for e in res.errors)
    assert any("Difficulty" in e for e in res.errors)


def test_adaptive_weak_concept_targeting_rules():
    mastery = {1: 0.25, 2: 0.90, 3: 0.50}
    mistakes = {1: 2, 2: 0, 3: 1}
    attempts = {1: 2, 2: 2, 3: 1}
    already_ai = {1: 0, 2: 0, 3: 0}

    plan = determine_weak_concept_targets(mastery, mistakes, attempts, already_ai, max_remaining_budget=4)
    planned_ids = [cid for cid, _ in plan]
    assert 1 in planned_ids  # Repeated mistakes -> top priority!
    assert 2 not in planned_ids  # Strong mastery (>= 0.80) with 0 mistakes -> skipped!
    assert planned_ids[0] == 1
    assert compute_target_difficulty(0.30) == 1
    assert compute_target_difficulty(0.55) == 2
    assert compute_target_difficulty(0.85) == 3


def test_graceful_fallback_when_api_key_missing_or_openai_fails():
    from app.services.ai_question_generator import _call_openai_chat_completions

    ctx = _sample_context()
    settings = Settings(OPENAI_API_KEY="sk-test", AI_QUESTION_GEN_ENABLED=True)

    def failing_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="Internal Server Error")

    client = httpx.Client(transport=httpx.MockTransport(failing_handler))
    try:
        assert _call_openai_chat_completions(ctx, settings, http_client=client) is None
    finally:
        client.close()

    disabled_settings = Settings(AI_PROVIDER="openai", OPENAI_API_KEY="", GEMINI_API_KEY="", AI_QUESTION_GEN_ENABLED=True)
    assert disabled_settings.ai_generation_ready is False

    gemini_settings = Settings(AI_PROVIDER="gemini", GEMINI_API_KEY="AIza-mock-key", AI_QUESTION_GEN_ENABLED=True)
    assert gemini_settings.ai_generation_ready is True
    assert gemini_settings.active_ai_provider == "gemini"
    assert gemini_settings.active_ai_model == "gemini-3.5-flash-lite"
    assert "generativelanguage.googleapis.com" in gemini_settings.active_ai_base_url
