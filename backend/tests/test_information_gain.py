"""Unit tests for binary entropy and Expected Information Gain (EIG)."""

import pytest

from app.intelligence.information_gain import binary_entropy, calculate_expected_information_gain


def test_binary_entropy_known_values():
    assert binary_entropy(0.0) == 0.0
    assert binary_entropy(1.0) == 0.0
    assert binary_entropy(0.5) == pytest.approx(1.0, abs=1e-12)
    assert binary_entropy(0.25) == pytest.approx(binary_entropy(0.75), abs=1e-12)


def test_eig_non_negative_and_positive_when_uncertain():
    calc = calculate_expected_information_gain(
        question_id=1,
        concept_id=1,
        mastery=0.5,
        p_guess=0.2,
        p_slip=0.1,
        p_transition=0.15,
    )
    assert calc.current_entropy == pytest.approx(1.0, abs=1e-12)
    assert calc.expected_posterior_entropy < calc.current_entropy
    assert calc.eig > 0.25
    assert calc.eig == pytest.approx(calc.current_entropy - calc.expected_posterior_entropy, abs=1e-12)


def test_eig_zero_at_certain_mastery():
    calc_zero = calculate_expected_information_gain(1, 1, mastery=0.0, p_guess=0.2, p_slip=0.1)
    calc_one = calculate_expected_information_gain(1, 1, mastery=1.0, p_guess=0.2, p_slip=0.1)
    assert calc_zero.eig == pytest.approx(0.0, abs=1e-12)
    assert calc_one.eig == pytest.approx(0.0, abs=1e-12)


def test_eig_higher_for_lower_noise_question():
    low_noise = calculate_expected_information_gain(1, 1, mastery=0.5, p_guess=0.10, p_slip=0.05)
    high_noise = calculate_expected_information_gain(2, 1, mastery=0.5, p_guess=0.35, p_slip=0.25)
    assert low_noise.eig > high_noise.eig
