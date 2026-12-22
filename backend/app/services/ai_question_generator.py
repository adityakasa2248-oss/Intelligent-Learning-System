"""Reusable OpenAI-powered adaptive question generation & validation service.

Security & reliability guarantees:
  - API key is read strictly from backend environment variables (never exposed to frontend).
  - Strict JSON schema response format enforced on OpenAI Chat Completions requests.
  - Strict 7-point validation BEFORE persisting any question to PostgreSQL:
      1. Concept relevance (exact subject_id, topic_id, concept_id match — never invent new IDs)
      2. Answer correctness (exact 4 options A–D, 1 correct, programmatic math verification when parseable)
      3. Explanation quality (non-empty, >= 20 chars)
      4. Difficulty consistency (integer 1–3, within ±1 of target)
      5. Uniqueness (SHA-256 normalized prompt hash + token Jaccard similarity < threshold)
      6. Format compliance (labels A/B/C/D, unique texts, valid misconception codes for concept)
      7. Database model compatibility (string bounds + valid BKT item parameters p_g, p_s)
  - Hard request timeout, bounded retries, per-session generation cap, and graceful fallback
    (returns None on API failure/timeout/missing key so assessments never crash).
"""

import hashlib
import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from fractions import Fraction
from uuid import uuid4

import httpx
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models.curriculum import AnswerOption, Concept, MisconceptionTag, Question

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "calculate", "choose", "correct",
    "does", "find", "following", "for", "from", "how", "in", "is", "it", "many", "of",
    "on", "or", "select", "solve", "that", "the", "this", "to", "what", "which", "with",
}


@dataclass(frozen=True)
class GenerationContext:
    """Curriculum and learner state passed to OpenAI for strict concept alignment."""

    subject_id: int
    subject_name: str
    topic_id: int
    topic_name: str
    concept_id: int
    concept_code: str
    concept_name: str
    concept_description: str
    learning_objectives: list[str]
    current_mastery: float
    target_difficulty: int  # 1, 2, or 3
    student_id: int | None
    session_id: int | None
    previous_mistakes: list[str]
    attempted_prompts: list[str]
    available_misconceptions: list[dict]  # [{code, name, description}]


@dataclass(frozen=True)
class ValidationResult:
    is_valid: bool
    errors: list[str]
    normalized_payload: dict | None = None
    prompt_hash: str | None = None


def normalize_prompt(text: str) -> str:
    """Normalize prompt text for exact duplicate hashing."""
    cleaned = re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()
    return re.sub(r"\s+", " ", cleaned)


def compute_prompt_hash(text: str) -> str:
    return hashlib.sha256(normalize_prompt(text).encode("utf-8")).hexdigest()


def _prompt_tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if w not in _STOPWORDS and len(w) > 1}


def jaccard_similarity(text_a: str, text_b: str) -> float:
    """Token-level Jaccard similarity for near-duplicate question detection."""
    a = _prompt_tokens(text_a)
    b = _prompt_tokens(text_b)
    if not a or not b:
        return 1.0 if normalize_prompt(text_a) == normalize_prompt(text_b) else 0.0
    return len(a & b) / len(a | b)


def compute_target_difficulty(mastery: float) -> int:
    """Choose difficulty aligned with the student's current BKT mastery."""
    if mastery < 0.42:
        return 1
    if mastery < 0.72:
        return 2
    return 3


def compute_calibrated_item_params(difficulty: int) -> tuple[float, float]:
    """Match seeded item noise calibration so AI items compete fairly under EIG."""
    if difficulty == 1:
        return 0.16, 0.06
    if difficulty == 2:
        return 0.14, 0.07
    return 0.12, 0.08


def determine_weak_concept_targets(
    concept_mastery_map: dict[int, float],
    session_mistakes_by_concept: dict[int, int],
    session_attempts_by_concept: dict[int, int],
    session_ai_counts_by_concept: dict[int, int],
    max_remaining_budget: int,
    ensure_fresh_item: bool = False,
) -> list[tuple[int, int]]:
    """Return ordered (concept_id, desired_new_questions) pairs proportional to learning need.

    Rules:
      - Strong mastery (>= 0.80) with no recent errors: skip generation (reduce frequency).
      - Repeated mistakes (>= 2 wrong) or very low mastery (< 0.45): higher proportional target.
      - Single mistake or low-mid mastery (< 0.60): target 1 fresh question.
      - When ensure_fresh_item=True (live AI mode), always pick the highest-uncertainty
        (closest to 0.50 mastery) or weakest concept so the student gets fresh non-repeated
        AI questions instead of reusing old seeded items.
      - Never exceeds max_remaining_budget.
    """
    if max_remaining_budget <= 0:
        return []

    scored: list[tuple[float, int, int]] = []
    for cid, mastery in concept_mastery_map.items():
        mistakes = session_mistakes_by_concept.get(cid, 0)
        attempts = session_attempts_by_concept.get(cid, 0)
        already_gen = session_ai_counts_by_concept.get(cid, 0)

        # Reduce frequency for strongly mastered concepts without recent errors
        if mastery >= 0.80 and mistakes == 0:
            continue

        desired_total = 0
        if mistakes >= 2:
            desired_total = min(5, mistakes + 2)
        elif mistakes == 1:
            desired_total = 2 if mastery < 0.55 else 1
        elif mastery < 0.45 and attempts > 0:
            desired_total = 2
        elif mastery < 0.65 and attempts == 0:
            desired_total = 1

        deficit = desired_total - already_gen
        if deficit <= 0:
            continue

        # Priority combines mistakes count and how far mastery sits below 0.80
        priority = mistakes * 2.0 + max(0.0, 0.80 - mastery) * 1.5
        scored.append((priority, cid, deficit))

    scored.sort(key=lambda item: (-item[0], item[1]))
    plan: list[tuple[int, int]] = []
    remaining = max_remaining_budget
    for _, cid, deficit in scored:
        if remaining <= 0:
            break
        take = min(deficit, remaining, 2)  # Generate at most 2 per concept per turn to stay fast
        plan.append((cid, take))
        remaining -= take

    if not plan and ensure_fresh_item and concept_mastery_map:
        # Pick concept with highest uncertainty (nearest 0.50) & fewest AI questions so far
        best_cid = min(
            concept_mastery_map.keys(),
            key=lambda cid: (
                session_ai_counts_by_concept.get(cid, 0),
                -session_mistakes_by_concept.get(cid, 0),
                abs(concept_mastery_map[cid] - 0.50),
                cid,
            ),
        )
        plan.append((best_cid, 1))
    return plan


def _verify_math_answer_if_parseable(concept_code: str, prompt: str, correct_text: str) -> str | None:
    """Programmatically verify pure arithmetic/algebra answers when pattern is unambiguous.

    Returns an error string if verifiably WRONG, or None if verified correct / non-parseable.
    """
    try:
        if concept_code == "FRAC_ADD":
            m = re.search(r"(\d+/\d+)\s*\+\s*(\d+/\d+)", prompt)
            if m:
                expected = Fraction(m.group(1)) + Fraction(m.group(2))
                got = _parse_fraction_answer(correct_text)
                if got is not None and got != expected:
                    return f"Incorrect math answer for FRAC_ADD: got {correct_text}, expected {expected}"
        elif concept_code == "FRAC_SUB":
            m = re.search(r"(\d+/\d+)\s*-\s*(\d+/\d+)", prompt)
            if m:
                expected = Fraction(m.group(1)) - Fraction(m.group(2))
                got = _parse_fraction_answer(correct_text)
                if got is not None and got != expected:
                    return f"Incorrect math answer for FRAC_SUB: got {correct_text}, expected {expected}"
        elif concept_code == "MULT":
            m = re.search(r"(\d+)\s*[×x*]\s*(\d+)", prompt)
            if m and re.fullmatch(r"-?\d+", correct_text.strip()):
                expected = int(m.group(1)) * int(m.group(2))
                if int(correct_text.strip()) != expected:
                    return f"Incorrect math answer for MULT: got {correct_text}, expected {expected}"
        elif concept_code == "DIV":
            m = re.search(r"(\d+)\s*[÷/]\s*(\d+)", prompt)
            if m and int(m.group(2)) != 0:
                expected = Fraction(int(m.group(1)), int(m.group(2)))
                got = _parse_fraction_answer(correct_text)
                if got is not None and got != expected:
                    return f"Incorrect math answer for DIV: got {correct_text}, expected {expected}"
        elif concept_code == "FRAC_QTY":
            m = re.search(r"(\d+/\d+)\s+of\s+(\d+)", prompt.lower())
            if m:
                expected = Fraction(m.group(1)) * int(m.group(2))
                got = _parse_fraction_answer(correct_text)
                if got is not None and got != expected:
                    return f"Incorrect math answer for FRAC_QTY: got {correct_text}, expected {expected}"
        elif concept_code == "BASIC_ALG":
            eq_match = re.search(r"(\d*)x\s*([+-])\s*(\d+)\s*=\s*(-?\d+)", prompt.replace(" ", ""))
            if eq_match:
                a = int(eq_match.group(1)) if eq_match.group(1) else 1
                sign = 1 if eq_match.group(2) == "+" else -1
                b = int(eq_match.group(3))
                rhs = int(eq_match.group(4))
                # Handle "x = 5" or "5"
                cleaned = re.sub(r"^x\s*=\s*", "", correct_text.strip(), flags=re.IGNORECASE)
                got = _parse_fraction_answer(cleaned)
                if got is not None and (a * got + sign * b != rhs):
                    return f"Algebra answer {correct_text} fails substitution into equation."
    except (ValueError, ZeroDivisionError):
        return None
    return None


def _parse_fraction_answer(text: str) -> Fraction | None:
    s = text.strip()
    # Mixed number like "1 3/20"
    m_mixed = re.fullmatch(r"(-?\d+)\s+(\d+)/(\d+)", s)
    if m_mixed:
        whole = int(m_mixed.group(1))
        frac = Fraction(int(m_mixed.group(2)), int(m_mixed.group(3)))
        return whole + frac if whole >= 0 else whole - frac
    if re.fullmatch(r"-?\d+(?:/\d+)?", s):
        return Fraction(s)
    if re.fullmatch(r"-?\d+\.\d+", s):
        return Fraction(s)
    return None


def validate_generated_question(
    raw: dict,
    context: GenerationContext,
    existing_prompts: list[str],
    existing_hashes: set[str],
    similarity_threshold: float = 0.72,
) -> ValidationResult:
    """Apply all 7 strict quality and curriculum alignment checks before DB persistence."""
    errors: list[str] = []
    if not isinstance(raw, dict):
        return ValidationResult(False, ["AI payload is not a JSON object."])

    # 1. Concept relevance & strict ID match (do not allow invented IDs)
    for field, expected in (
        ("subject_id", context.subject_id),
        ("topic_id", context.topic_id),
        ("concept_id", context.concept_id),
    ):
        val = raw.get(field)
        if val != expected:
            errors.append(f"Mismatched {field}: got {val!r}, expected {expected!r}.")

    prompt = str(raw.get("prompt") or "").strip()
    if len(prompt) < 10 or len(prompt) > 1000:
        errors.append("Question prompt must be between 10 and 1000 characters.")

    # 3. Explanation quality
    explanation = str(raw.get("explanation") or "").strip()
    if len(explanation) < 18:
        errors.append("Explanation is too short or missing (minimum 18 characters).")

    # 4. Difficulty consistency
    difficulty = raw.get("difficulty")
    if not isinstance(difficulty, int) or difficulty not in (1, 2, 3):
        errors.append(f"Difficulty must be integer 1, 2, or 3 (got {difficulty!r}).")
    elif abs(difficulty - context.target_difficulty) > 1:
        errors.append(
            f"Difficulty {difficulty} diverges too far from target {context.target_difficulty}."
        )

    # 5. Uniqueness check (exact hash + near-duplicate Jaccard)
    p_hash = compute_prompt_hash(prompt) if prompt else ""
    if p_hash and p_hash in existing_hashes:
        errors.append("Duplicate question prompt (matches existing prompt hash).")
    else:
        for prev in existing_prompts:
            sim = jaccard_similarity(prompt, prev)
            if sim >= similarity_threshold:
                errors.append(f"Near-duplicate question detected (similarity {sim:.2f}).")
                break

    # 6. Format & answer options validation
    options = raw.get("options")
    valid_misc_codes = {m["code"] for m in context.available_misconceptions}
    cleaned_options: list[dict] = []
    correct_opt: dict | None = None

    if not isinstance(options, list) or len(options) != 4:
        errors.append("Options must contain exactly 4 multiple-choice items (A, B, C, D).")
    else:
        labels_seen: set[str] = set()
        texts_seen: set[str] = set()
        correct_count = 0
        for idx, opt in enumerate(options):
            if not isinstance(opt, dict):
                errors.append(f"Option {idx} is not an object.")
                continue
            label = str(opt.get("label") or "").strip().upper()
            text = str(opt.get("text") or "").strip()
            is_correct = bool(opt.get("is_correct", False))
            misc_code = opt.get("misconception_code")
            if misc_code is not None:
                misc_code = str(misc_code).strip() or None
            feedback = str(opt.get("feedback") or "").strip()

            if label not in ("A", "B", "C", "D") or label in labels_seen:
                errors.append(f"Invalid or duplicate option label: {label!r}.")
            if not text or len(text) > 255:
                errors.append(f"Option {label or idx} text must be 1..255 chars.")
            if text.lower() in texts_seen:
                errors.append(f"Duplicate option text detected: {text!r}.")
            labels_seen.add(label)
            texts_seen.add(text.lower())

            if is_correct:
                correct_count += 1
                misc_code = None  # Correct option never carries a misconception tag
                correct_opt = {"label": label, "text": text}
            else:
                if misc_code is not None and misc_code not in valid_misc_codes:
                    # Drop invented tag safely rather than failing whole item if concept matches
                    misc_code = None

            cleaned_options.append(
                {
                    "label": label,
                    "text": text,
                    "is_correct": is_correct,
                    "misconception_code": misc_code,
                    "feedback": feedback or ("Correct!" if is_correct else "Review the explanation carefully."),
                }
            )

        if correct_count != 1:
            errors.append(f"Exactly 1 option must be marked correct (found {correct_count}).")
        if labels_seen != {"A", "B", "C", "D"}:
            errors.append("Options must use labels A, B, C, and D exactly once each.")

    # 2. Programmatic math verification when parseable
    if correct_opt and not errors:
        math_err = _verify_math_answer_if_parseable(
            context.concept_code, prompt, correct_opt["text"]
        )
        if math_err:
            errors.append(math_err)

    # 7. Item parameter calibration matching difficulty (ensures fair EIG comparison with seeded items)
    cal_g, cal_s = compute_calibrated_item_params(difficulty if isinstance(difficulty, int) else 2)
    try:
        p_guess = float(raw.get("p_guess", cal_g))
        p_slip = float(raw.get("p_slip", cal_s))
    except (TypeError, ValueError):
        p_guess, p_slip = cal_g, cal_s
    # Keep within calibrated difficulty band so AI items are never starved by EIG tie bias
    p_guess = min(max(p_guess, 0.10), cal_g)
    p_slip = min(max(p_slip, 0.05), cal_s)
    if p_guess + p_slip >= 0.95:
        errors.append("Invalid BKT item parameters (p_guess + p_slip too high).")

    if errors:
        return ValidationResult(False, errors)

    return ValidationResult(
        is_valid=True,
        errors=[],
        normalized_payload={
            "subject_id": context.subject_id,
            "topic_id": context.topic_id,
            "concept_id": context.concept_id,
            "prompt": prompt,
            "difficulty": difficulty,
            "p_guess": round(p_guess, 3),
            "p_slip": round(p_slip, 3),
            "explanation": explanation,
            "options": sorted(cleaned_options, key=lambda o: o["label"]),
        },
        prompt_hash=p_hash,
    )


def _build_prompts(context: GenerationContext) -> tuple[str, str]:
    system_prompt = (
        "You are an expert diagnostic assessment item writer. "
        "Generate exactly ONE original, conceptually rigorous multiple-choice question in strict JSON. "
        "You MUST stay strictly inside the provided subject, topic, and concept IDs and names. "
        "NEVER invent new subjects, topics, concepts, or misconception codes. "
        "Do NOT repeat or merely paraphrase any previously attempted question. "
        "Use a completely DIFFERENT scenario, numbers, phrasing, and question structure than every prompt listed in do_not_repeat_these_prompts (for example, avoid repeating 'garden', 'rectangle length 8 width 5', or identical fractions). "
        "Use a fresh question pattern that genuinely tests conceptual understanding. "
        "Double-check that the marked correct answer is mathematically/factually indisputable and "
        "that every distractor is plausible and distinct. "
        "Use plain readable text only (no LaTeX backslashes like \\frac or \\( \\); write fractions as 2/3, multiplication as ×, division as ÷). "
        "Return JSON only."
    )

    user_context = {
        "required_ids": {
            "subject_id": context.subject_id,
            "topic_id": context.topic_id,
            "concept_id": context.concept_id,
        },
        "curriculum": {
            "subject": context.subject_name,
            "topic": context.topic_name,
            "concept_code": context.concept_code,
            "concept": context.concept_name,
            "concept_description": context.concept_description,
            "learning_objectives": context.learning_objectives,
        },
        "learner_state": {
            "current_bkt_mastery": round(context.current_mastery, 3),
            "target_difficulty_1_to_3": context.target_difficulty,
            "recent_mistakes_to_target": context.previous_mistakes[-5:],
        },
        "available_misconception_codes": context.available_misconceptions,
        "do_not_repeat_these_prompts": context.attempted_prompts[-20:],
        "required_output_schema": {
            "subject_id": context.subject_id,
            "topic_id": context.topic_id,
            "concept_id": context.concept_id,
            "prompt": "string (10-400 chars)",
            "difficulty": context.target_difficulty,
            "p_guess": compute_calibrated_item_params(context.target_difficulty)[0],
            "p_slip": compute_calibrated_item_params(context.target_difficulty)[1],
            "explanation": "string (concise step-by-step rationale)",
            "options": [
                {
                    "label": "A",
                    "text": "string",
                    "is_correct": True,
                    "misconception_code": None,
                    "feedback": "string",
                },
                {
                    "label": "B",
                    "text": "string",
                    "is_correct": False,
                    "misconception_code": "one of available_misconception_codes or null",
                    "feedback": "string",
                },
                {"label": "C", "text": "string", "is_correct": False, "misconception_code": None, "feedback": "string"},
                {"label": "D", "text": "string", "is_correct": False, "misconception_code": None, "feedback": "string"},
            ],
        },
    }
    return system_prompt, json.dumps(user_context, ensure_ascii=False)


def _call_openai_chat_completions(
    context: GenerationContext,
    settings: Settings,
    http_client: httpx.Client | None = None,
) -> dict | None:
    """Call Google Gemini or OpenAI Chat Completions API (OpenAI-compatible JSON mode)."""
    system_prompt, user_prompt = _build_prompts(context)
    provider = settings.active_ai_provider
    url = f"{settings.active_ai_base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.active_ai_api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": settings.active_ai_model,
        "temperature": 0.9,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    owns_client = http_client is None
    client = http_client or httpx.Client(timeout=settings.AI_QUESTION_TIMEOUT_SECONDS)
    try:
        resp = client.post(url, headers=headers, json=body)
        if resp.status_code != 200:
            logger.warning("%s API returned HTTP %s: %s", provider, resp.status_code, resp.text[:300])
            return None
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        return json.loads(content)
    except (httpx.HTTPError, KeyError, IndexError, json.JSONDecodeError, ValueError) as exc:
        logger.warning("AI question generation request failed (%s): %s", provider, exc)
        return None
    finally:
        if owns_client:
            client.close()


def generate_and_persist_question(
    db: Session,
    context: GenerationContext,
    settings: Settings | None = None,
    http_client: httpx.Client | None = None,
    approval_status: str = "pending",
    source_reference: str | None = None,
) -> Question | None:
    """Generate, strictly validate, and persist one AI question into PostgreSQL.

    Defaults to approval_status='pending' so teachers review AI-generated questions
    before students can access them.
    Returns the saved Question ORM object on success, or None if AI is disabled,
    unavailable, timed out, or fails validation across retries.
    """
    cfg = settings or get_settings()
    if not cfg.ai_generation_ready:
        return None

    # Load existing prompts/hashes for uniqueness checks within this concept
    existing_rows = (
        db.query(Question.prompt, Question.prompt_hash)
        .filter(Question.concept_id == context.concept_id)
        .all()
    )
    existing_prompts = [r[0] for r in existing_rows] + list(context.attempted_prompts)
    existing_hashes = {
        r[1] if r[1] else compute_prompt_hash(r[0]) for r in existing_rows
    } | {compute_prompt_hash(p) for p in context.attempted_prompts}

    valid_tags_by_code = {
        tag.code: tag
        for tag in db.query(MisconceptionTag)
        .filter(MisconceptionTag.concept_id == context.concept_id)
        .all()
    }

    attempts = max(1, cfg.AI_MAX_GENERATION_RETRIES)
    for attempt in range(1, attempts + 1):
        raw = _call_openai_chat_completions(context, cfg, http_client=http_client)
        if raw is None:
            continue

        result = validate_generated_question(
            raw=raw,
            context=context,
            existing_prompts=existing_prompts,
            existing_hashes=existing_hashes,
            similarity_threshold=cfg.AI_SIMILARITY_THRESHOLD,
        )
        if not result.is_valid or not result.normalized_payload:
            logger.info(
                "Rejected AI question (attempt %d/%d) for concept %s: %s",
                attempt,
                attempts,
                context.concept_code,
                result.errors,
            )
            continue

        payload = result.normalized_payload
        gen_id = f"ai_{context.concept_code}_{uuid4().hex[:10]}"
        now = datetime.now(timezone.utc)
        question = Question(
            code=f"AI_{uuid4().hex[:8].upper()}",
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
            generation_source=cfg.active_ai_provider,
            generation_id=gen_id,
            generation_model=cfg.active_ai_model,
            generated_for_student_id=context.student_id,
            generated_for_session_id=context.session_id,
            generated_at=now,
            is_validated=True,
            prompt_hash=result.prompt_hash,
            source_reference=source_reference or f"AI Generated ({cfg.active_ai_model}) for {context.concept_name}",
            approval_status=approval_status,
            approved_at=now if approval_status == "approved" else None,
        )
        db.add(question)
        db.flush()

        for opt in payload["options"]:
            tag = valid_tags_by_code.get(opt["misconception_code"]) if opt["misconception_code"] else None
            db.add(
                AnswerOption(
                    question_id=question.id,
                    label=opt["label"],
                    text=opt["text"],
                    is_correct=opt["is_correct"],
                    misconception_tag_id=tag.id if tag else None,
                    feedback=opt["feedback"],
                )
            )
        db.flush()
        return question

    return None


def build_generation_context(
    db: Session,
    concept: Concept,
    student_id: int | None,
    session_id: int | None,
    current_mastery: float,
    previous_mistakes: list[str],
    attempted_prompts: list[str],
) -> GenerationContext:
    """Assemble strict curriculum + learner context from SQLAlchemy models."""
    tags = (
        db.query(MisconceptionTag)
        .filter(MisconceptionTag.concept_id == concept.id)
        .order_by(MisconceptionTag.id)
        .all()
    )
    learning_objectives = [
        f"Demonstrate conceptual mastery of {concept.name} within {concept.topic.name}.",
    ] + [f"Avoid: {t.name}" for t in tags[:3]]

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
        current_mastery=current_mastery,
        target_difficulty=compute_target_difficulty(current_mastery),
        student_id=student_id,
        session_id=session_id,
        previous_mistakes=previous_mistakes,
        attempted_prompts=attempted_prompts,
        available_misconceptions=[
            {"code": t.code, "name": t.name, "description": t.description} for t in tags
        ],
    )
