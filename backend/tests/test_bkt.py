"""Unit tests for Bayesian Knowledge Tracing (BKT)."""

import pytest

from app.intelligence.bkt import (
    BKTParameters,
    apply_learning_transition,
    classify_mastery_level,
    posterior_given_correct,
    posterior_given_incorrect,
    update_mastery,
)


def test_bkt_parameters_validation():
    params = BKTParameters(p_l0=0.35, p_t=0.15, p_g=0.20, p_s=0.10)
    assert params.p_l0 == 0.35

    with pytest.raises(ValueError):
        BKTParameters(p_l0=0.0)
    with pytest.raises(ValueError):
        BKTParameters(p_l0=1.0)
    with pytest.raises(ValueError):
        BKTParameters(p_g=0.6, p_s=0.5)  # violates identifiability p_g + p_s < 1


def test_posterior_given_correct_exact_formula():
    # M=0.4, S=0.1, G=0.2 => P(correct)=0.4*0.9 + 0.6*0.2 = 0.48
    # P(L|correct) = 0.36 / 0.48 = 0.75
    post = posterior_given_correct(mastery=0.4, p_guess=0.2, p_slip=0.1)
    assert post == pytest.approx(0.75, abs=1e-9)


def test_posterior_given_incorrect_exact_formula():
    # M=0.4, S=0.1, G=0.2 => P(incorrect)=0.52
    # P(L|incorrect) = 0.4*0.1 / 0.52 = 0.04 / 0.52
    post = posterior_given_incorrect(mastery=0.4, p_guess=0.2, p_slip=0.1)
    assert post == pytest.approx(0.04 / 0.52, abs=1e-9)


def test_learning_transition_exact_formula():
    assert apply_learning_transition(0.6, 0.25) == pytest.approx(0.7, abs=1e-9)


def test_update_mastery_correct_and_incorrect_direction():
    res_correct = update_mastery(0.5, True, p_transition=0.15, p_guess=0.2, p_slip=0.1)
    res_incorrect = update_mastery(0.5, False, p_transition=0.15, p_guess=0.2, p_slip=0.1)

    assert res_correct.posterior_mastery > 0.5
    assert res_incorrect.posterior_mastery < 0.5
    assert res_correct.next_mastery > res_correct.posterior_mastery
    assert res_correct.next_mastery > res_incorrect.next_mastery


def test_separate_concept_mastery_independence():
    concept_a = update_mastery(0.35, True, 0.14, 0.20, 0.08).next_mastery
    concept_b = update_mastery(0.35, False, 0.14, 0.20, 0.08).next_mastery
    assert concept_a > 0.7
    assert concept_b < 0.25
    assert classify_mastery_level(0.85) == "mastered"
    assert classify_mastery_level(0.60) == "developing"
    assert classify_mastery_level(0.30) == "needs_support"
