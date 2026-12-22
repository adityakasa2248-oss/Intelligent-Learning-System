"""Response prediction module.

Implements:
  P(correct) = M * (1 - S) + (1 - M) * G

Where:
  M = Current mastery probability for the question's concept
  S = Slip probability
  G = Guess probability
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ResponsePrediction:
    """Predicted outcome probabilities for a single candidate question."""

    question_id: int
    concept_id: int
    mastery: float
    p_guess: float
    p_slip: float
    p_correct: float
    p_incorrect: float


def predict_correct_probability(mastery: float, p_guess: float, p_slip: float) -> float:
    """Predict P(correct) = M(1 - S) + (1 - M)G."""
    if not (0.0 <= mastery <= 1.0):
        raise ValueError(f"mastery must be in [0, 1], got {mastery}")
    if not (0.0 <= p_guess <= 1.0):
        raise ValueError(f"p_guess must be in [0, 1], got {p_guess}")
    if not (0.0 <= p_slip <= 1.0):
        raise ValueError(f"p_slip must be in [0, 1], got {p_slip}")
    return mastery * (1.0 - p_slip) + (1.0 - mastery) * p_guess


def predict_response(
    question_id: int,
    concept_id: int,
    mastery: float,
    p_guess: float,
    p_slip: float,
) -> ResponsePrediction:
    """Return full predicted outcome distribution for a candidate question."""
    p_correct = predict_correct_probability(mastery, p_guess, p_slip)
    return ResponsePrediction(
        question_id=question_id,
        concept_id=concept_id,
        mastery=mastery,
        p_guess=p_guess,
        p_slip=p_slip,
        p_correct=p_correct,
        p_incorrect=1.0 - p_correct,
    )
