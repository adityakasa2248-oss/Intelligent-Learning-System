"""Unit tests for response prediction."""

import pytest

from app.intelligence.response_prediction import predict_correct_probability, predict_response


def test_predict_correct_exact_formula():
    # P(correct) = M(1 - S) + (1 - M)G = 0.7*0.9 + 0.3*0.2 = 0.63 + 0.06 = 0.69
    assert predict_correct_probability(0.7, p_guess=0.2, p_slip=0.1) == pytest.approx(0.69, abs=1e-9)


def test_predict_correct_boundaries():
    assert predict_correct_probability(1.0, p_guess=0.2, p_slip=0.1) == pytest.approx(0.9)
    assert predict_correct_probability(0.0, p_guess=0.2, p_slip=0.1) == pytest.approx(0.2)


def test_predict_response_probabilities_sum_to_one():
    pred = predict_response(question_id=1, concept_id=2, mastery=0.45, p_guess=0.18, p_slip=0.09)
    assert pred.p_correct + pred.p_incorrect == pytest.approx(1.0, abs=1e-12)
    assert pred.question_id == 1
    assert pred.concept_id == 2
