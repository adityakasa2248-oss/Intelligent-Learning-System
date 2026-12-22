"""Adaptive question selection module.

Ranks all eligible unused questions using Expected Information Gain (EIG)
computed from the student's current per-concept mastery estimates, and selects
the question with the highest EIG.

Tie-breaking (only when EIG values are effectively equal within 1e-9):
  1. Concept with fewer questions already asked in this session (broad diagnostic coverage).
  2. Concept with lower current mastery (prioritize potential weaknesses).
  3. Medium difficulty (2) before easy (1) before hard (3) for balanced discrimination.
  4. Deterministic question_id ascending.
"""

import random
from dataclasses import dataclass
from typing import Mapping, Sequence

from app.intelligence.information_gain import EIGCalculation, calculate_expected_information_gain


@dataclass(frozen=True)
class CandidateQuestion:
    """Minimal representation of a question needed for adaptive selection."""

    question_id: int
    code: str
    concept_id: int
    concept_name: str
    difficulty: int
    p_guess: float
    p_slip: float
    p_transition: float
    subject_id: int | None = None
    topic_id: int | None = None


@dataclass(frozen=True)
class SelectionDecision:
    """Chosen question along with full quantitative justification."""

    question: CandidateQuestion
    strategy: str
    eig_details: EIGCalculation
    candidate_count: int
    ranked_preview: tuple[tuple[int, float], ...]
    selection_reason: str


def filter_unused_questions(
    all_questions: Sequence[CandidateQuestion],
    used_question_ids: set[int],
    subject_id: int | None = None,
) -> list[CandidateQuestion]:
    """Return active unused questions, optionally restricted strictly to one subject_id."""
    return [
        q
        for q in all_questions
        if q.question_id not in used_question_ids
        and (subject_id is None or q.subject_id == subject_id)
    ]


def rank_candidates_by_eig(
    unused_questions: Sequence[CandidateQuestion],
    mastery_by_concept: Mapping[int, float],
    concept_counts_in_session: Mapping[int, int] | None = None,
) -> list[tuple[CandidateQuestion, EIGCalculation]]:
    """Calculate EIG for every unused question and rank descending by EIG."""
    counts = concept_counts_in_session or {}
    scored: list[tuple[CandidateQuestion, EIGCalculation]] = []

    for q in unused_questions:
        if q.concept_id not in mastery_by_concept:
            raise ValueError(f"Missing mastery estimate for concept_id={q.concept_id}")
        mastery = mastery_by_concept[q.concept_id]
        calc = calculate_expected_information_gain(
            question_id=q.question_id,
            concept_id=q.concept_id,
            mastery=mastery,
            p_guess=q.p_guess,
            p_slip=q.p_slip,
            p_transition=q.p_transition,
        )
        scored.append((q, calc))

    difficulty_rank = {2: 0, 1: 1, 3: 2}
    scored.sort(
        key=lambda item: (
            -round(item[1].eig, 9),
            counts.get(item[0].concept_id, 0),
            round(item[1].mastery, 6),
            difficulty_rank.get(item[0].difficulty, 3),
            item[0].question_id,
        )
    )
    return scored


def select_next_question(
    all_questions: Sequence[CandidateQuestion],
    used_question_ids: set[int],
    mastery_by_concept: Mapping[int, float],
    strategy: str = "adaptive",
    concept_counts_in_session: Mapping[int, int] | None = None,
    rng: random.Random | None = None,
    subject_id: int | None = None,
) -> SelectionDecision | None:
    """Select the next unused question under 'adaptive', 'fixed', or 'random' strategy.

    When subject_id is supplied, selection is strictly restricted to that subject so
    Expected Information Gain never mixes questions across subjects.
    Returns None gracefully when no unused questions remain.
    """
    unused = filter_unused_questions(all_questions, used_question_ids, subject_id=subject_id)
    if not unused:
        return None

    strategy_norm = strategy.lower()
    if strategy_norm == "adaptive":
        ranked = rank_candidates_by_eig(unused, mastery_by_concept, concept_counts_in_session)
        chosen_q, calc = ranked[0]
        reason = (
            f"Selected {chosen_q.code} ({chosen_q.concept_name}, difficulty {chosen_q.difficulty}) "
            f"because it achieved the highest Expected Information Gain ({calc.eig:.4f} bits) "
            f"among {len(unused)} unused candidate question(s). Current concept mastery is "
            f"{calc.mastery * 100:.1f}% (entropy {calc.current_entropy:.4f} bits), with predicted "
            f"P(correct) = {calc.p_correct * 100:.1f}% and expected posterior entropy "
            f"{calc.expected_posterior_entropy:.4f} bits."
        )
        return SelectionDecision(
            question=chosen_q,
            strategy="adaptive",
            eig_details=calc,
            candidate_count=len(unused),
            ranked_preview=tuple((q.question_id, round(c.eig, 6)) for q, c in ranked[:5]),
            selection_reason=reason,
        )

    if strategy_norm == "fixed":
        ordered = sorted(unused, key=lambda q: (q.difficulty, q.concept_id, q.question_id))
        chosen_q = ordered[0]
        mastery = mastery_by_concept[chosen_q.concept_id]
        calc = calculate_expected_information_gain(
            question_id=chosen_q.question_id,
            concept_id=chosen_q.concept_id,
            mastery=mastery,
            p_guess=chosen_q.p_guess,
            p_slip=chosen_q.p_slip,
            p_transition=chosen_q.p_transition,
        )
        reason = (
            f"Fixed easy-to-hard baseline selected {chosen_q.code} ({chosen_q.concept_name}, "
            f"difficulty {chosen_q.difficulty}) from {len(unused)} unused question(s). "
            f"Reference EIG: {calc.eig:.4f} bits."
        )
        return SelectionDecision(
            question=chosen_q,
            strategy="fixed",
            eig_details=calc,
            candidate_count=len(unused),
            ranked_preview=((chosen_q.question_id, round(calc.eig, 6)),),
            selection_reason=reason,
        )

    if strategy_norm == "random":
        generator = rng or random.Random()
        chosen_q = generator.choice(unused)
        mastery = mastery_by_concept[chosen_q.concept_id]
        calc = calculate_expected_information_gain(
            question_id=chosen_q.question_id,
            concept_id=chosen_q.concept_id,
            mastery=mastery,
            p_guess=chosen_q.p_guess,
            p_slip=chosen_q.p_slip,
            p_transition=chosen_q.p_transition,
        )
        reason = (
            f"Random baseline selected {chosen_q.code} ({chosen_q.concept_name}) uniformly from "
            f"{len(unused)} unused question(s). Reference EIG: {calc.eig:.4f} bits."
        )
        return SelectionDecision(
            question=chosen_q,
            strategy="random",
            eig_details=calc,
            candidate_count=len(unused),
            ranked_preview=((chosen_q.question_id, round(calc.eig, 6)),),
            selection_reason=reason,
        )

    raise ValueError(f"Unsupported selection strategy: {strategy}")
