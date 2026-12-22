"""Entropy and Expected Information Gain (EIG) module.

Calculates Shannon binary entropy H(L) in bits and the expected reduction in
uncertainty about current concept mastery L after observing response Y in {0, 1}:

  H(p) = -p * log2(p) - (1 - p) * log2(1 - p)

  EIG(L; Y) = H(M) - [ P(Y=1) * H(P(L | Y=1)) + P(Y=0) * H(P(L | Y=0)) ]

Because the BKT posterior equations and response prediction share the exact same
(M, G, S) parameters, by concavity of binary entropy (Jensen's inequality),
EIG is mathematically guaranteed to be >= 0.
"""

import math
from dataclasses import dataclass

from app.intelligence.bkt import (
    apply_learning_transition,
    posterior_given_correct,
    posterior_given_incorrect,
)
from app.intelligence.response_prediction import predict_correct_probability


@dataclass(frozen=True)
class EIGCalculation:
    """Complete EIG diagnostic breakdown for one candidate question."""

    question_id: int
    concept_id: int
    mastery: float
    p_guess: float
    p_slip: float
    p_correct: float
    p_incorrect: float
    posterior_if_correct: float
    posterior_if_incorrect: float
    next_mastery_if_correct: float
    next_mastery_if_incorrect: float
    current_entropy: float
    entropy_if_correct: float
    entropy_if_incorrect: float
    expected_posterior_entropy: float
    eig: float


def binary_entropy(probability: float) -> float:
    """Compute Shannon binary entropy H(p) in bits with safe boundary handling."""
    if not (0.0 <= probability <= 1.0):
        raise ValueError(f"probability must be in [0, 1], got {probability}")
    if probability <= 0.0 or probability >= 1.0:
        return 0.0
    return -(probability * math.log2(probability) + (1.0 - probability) * math.log2(1.0 - probability))


def calculate_expected_information_gain(
    question_id: int,
    concept_id: int,
    mastery: float,
    p_guess: float,
    p_slip: float,
    p_transition: float = 0.0,
) -> EIGCalculation:
    """Compute Expected Information Gain (EIG) in bits for asking a question."""
    current_h = binary_entropy(mastery)
    p_correct = predict_correct_probability(mastery, p_guess, p_slip)
    p_incorrect = 1.0 - p_correct

    post_correct = posterior_given_correct(mastery, p_guess, p_slip)
    post_incorrect = posterior_given_incorrect(mastery, p_guess, p_slip)

    h_correct = binary_entropy(post_correct)
    h_incorrect = binary_entropy(post_incorrect)

    expected_post_h = (p_correct * h_correct) + (p_incorrect * h_incorrect)
    raw_eig = current_h - expected_post_h
    # Guard against tiny negative floating-point rounding near zero (e.g., -1e-16)
    eig = 0.0 if raw_eig < 0.0 and raw_eig > -1e-12 else max(0.0, raw_eig)

    next_correct = apply_learning_transition(post_correct, p_transition)
    next_incorrect = apply_learning_transition(post_incorrect, p_transition)

    return EIGCalculation(
        question_id=question_id,
        concept_id=concept_id,
        mastery=mastery,
        p_guess=p_guess,
        p_slip=p_slip,
        p_correct=p_correct,
        p_incorrect=p_incorrect,
        posterior_if_correct=post_correct,
        posterior_if_incorrect=post_incorrect,
        next_mastery_if_correct=next_correct,
        next_mastery_if_incorrect=next_incorrect,
        current_entropy=current_h,
        entropy_if_correct=h_correct,
        entropy_if_incorrect=h_incorrect,
        expected_posterior_entropy=expected_post_h,
        eig=eig,
    )
