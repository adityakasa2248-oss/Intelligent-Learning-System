"""Unit tests for adaptive question selection."""

import pytest

from app.intelligence.adaptive_selector import (
    CandidateQuestion,
    rank_candidates_by_eig,
    select_next_question,
)
from app.intelligence.information_gain import calculate_expected_information_gain


def _sample_candidates() -> list[CandidateQuestion]:
    return [
        CandidateQuestion(1, "Q1", 1, "Fraction Addition", 1, 0.25, 0.10, 0.14),
        CandidateQuestion(2, "Q2", 1, "Fraction Addition", 3, 0.10, 0.08, 0.14),
        CandidateQuestion(3, "Q3", 2, "Multiplication", 2, 0.20, 0.10, 0.15),
        CandidateQuestion(4, "Q4", 3, "Basic Algebra", 2, 0.15, 0.07, 0.15),
    ]


def test_adaptive_selection_picks_highest_eig_unused_question():
    candidates = _sample_candidates()
    mastery = {
        1: 0.90,  # almost certain mastered -> low EIG
        2: 0.12,  # almost certain unmastered -> lower EIG
        3: 0.50,  # maximum uncertainty -> highest EIG!
    }
    decision = select_next_question(candidates, used_question_ids=set(), mastery_by_concept=mastery)
    assert decision is not None

    # Verify explicitly against manual EIG calculation over all unused candidates
    eigs = {
        q.question_id: calculate_expected_information_gain(
            q.question_id, q.concept_id, mastery[q.concept_id], q.p_guess, q.p_slip, q.p_transition
        ).eig
        for q in candidates
    }
    max_eig = max(eigs.values())
    assert decision.eig_details.eig == pytest.approx(max_eig, abs=1e-12)
    assert decision.question.question_id == 4  # Concept 3 has M=0.50 and lowest noise


def test_adaptive_selection_prevents_duplicates_and_finishes_gracefully():
    candidates = _sample_candidates()
    mastery = {1: 0.45, 2: 0.50, 3: 0.48}
    used: set[int] = set()

    for _ in range(len(candidates)):
        decision = select_next_question(candidates, used_question_ids=used, mastery_by_concept=mastery)
        assert decision is not None
        assert decision.question.question_id not in used
        used.add(decision.question.question_id)

    # No unused questions left -> returns None gracefully
    assert select_next_question(candidates, used_question_ids=used, mastery_by_concept=mastery) is None


def test_rank_candidates_is_descending_by_eig():
    candidates = _sample_candidates()
    mastery = {1: 0.50, 2: 0.85, 3: 0.25}
    ranked = rank_candidates_by_eig(candidates, mastery)
    eig_values = [calc.eig for _, calc in ranked]
    assert eig_values == sorted(eig_values, reverse=True)
