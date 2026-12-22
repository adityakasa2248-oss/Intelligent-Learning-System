"""Bayesian Knowledge Tracing (BKT) module.

Independent of FastAPI and SQLAlchemy so it can be tested and reused directly.
Implements standard four-parameter BKT per concept:
  - p_l0: initial knowledge probability P(L0)
  - p_t:  learning / transition probability P(T)
  - p_g:  guess probability P(G)
  - p_s:  slip probability P(S)

Update equations:
  P(correct)       = P(L) * (1 - P(S)) + (1 - P(L)) * P(G)
  P(incorrect)     = 1 - P(correct)
  P(L | correct)   = P(L) * (1 - P(S)) / P(correct)
  P(L | incorrect) = P(L) * P(S) / P(incorrect)
  P(L_next)        = P(L | response) + (1 - P(L | response)) * P(T)
"""

from dataclasses import dataclass

from app.intelligence.response_prediction import predict_correct_probability


@dataclass(frozen=True)
class BKTParameters:
    """Validated BKT parameters for a single concept or item."""

    p_l0: float = 0.35
    p_t: float = 0.15
    p_g: float = 0.20
    p_s: float = 0.10

    def __post_init__(self) -> None:
        if not (0.0 < self.p_l0 < 1.0):
            raise ValueError(f"p_l0 must be strictly between 0 and 1, got {self.p_l0}")
        if not (0.0 <= self.p_t < 1.0):
            raise ValueError(f"p_t must be in [0, 1), got {self.p_t}")
        if not (0.0 <= self.p_g < 1.0):
            raise ValueError(f"p_g must be in [0, 1), got {self.p_g}")
        if not (0.0 <= self.p_s < 1.0):
            raise ValueError(f"p_s must be in [0, 1), got {self.p_s}")
        if self.p_g + self.p_s >= 1.0:
            raise ValueError(
                f"Identifiability violated: p_g + p_s must be < 1.0 (got {self.p_g} + {self.p_s})"
            )


@dataclass(frozen=True)
class BKTUpdateResult:
    """Detailed result of one BKT mastery update step."""

    prior_mastery: float
    predicted_p_correct: float
    is_correct: bool
    posterior_mastery: float
    next_mastery: float
    p_transition: float
    p_guess: float
    p_slip: float


def _validate_probability(value: float, name: str) -> None:
    if not (0.0 <= value <= 1.0):
        raise ValueError(f"{name} must be in [0, 1], got {value}")


def _validate_item_params(p_guess: float, p_slip: float) -> None:
    _validate_probability(p_guess, "p_guess")
    _validate_probability(p_slip, "p_slip")
    if p_guess + p_slip >= 1.0:
        raise ValueError(
            f"Item parameters violate identifiability: p_guess + p_slip must be < 1.0 "
            f"(got {p_guess} + {p_slip})"
        )


def posterior_given_correct(mastery: float, p_guess: float, p_slip: float) -> float:
    """Compute P(L | correct) = P(L)(1 - P(S)) / P(correct)."""
    _validate_probability(mastery, "mastery")
    _validate_item_params(p_guess, p_slip)
    p_correct = predict_correct_probability(mastery, p_guess, p_slip)
    if p_correct <= 0.0:
        return 0.0
    return max(0.0, min(1.0, (mastery * (1.0 - p_slip)) / p_correct))


def posterior_given_incorrect(mastery: float, p_guess: float, p_slip: float) -> float:
    """Compute P(L | incorrect) = P(L)P(S) / P(incorrect)."""
    _validate_probability(mastery, "mastery")
    _validate_item_params(p_guess, p_slip)
    p_incorrect = 1.0 - predict_correct_probability(mastery, p_guess, p_slip)
    if p_incorrect <= 0.0:
        return 1.0
    return max(0.0, min(1.0, (mastery * p_slip) / p_incorrect))


def apply_learning_transition(posterior: float, p_transition: float) -> float:
    """Compute P(L_next) = P(L | response) + (1 - P(L | response)) * P(T)."""
    _validate_probability(posterior, "posterior")
    if not (0.0 <= p_transition < 1.0):
        raise ValueError(f"p_transition must be in [0, 1), got {p_transition}")
    return max(0.0, min(1.0, posterior + (1.0 - posterior) * p_transition))


def update_mastery(
    prior_mastery: float,
    is_correct: bool,
    p_transition: float,
    p_guess: float,
    p_slip: float,
) -> BKTUpdateResult:
    """Perform a full BKT update for a single student response."""
    _validate_probability(prior_mastery, "prior_mastery")
    _validate_item_params(p_guess, p_slip)
    if not (0.0 <= p_transition < 1.0):
        raise ValueError(f"p_transition must be in [0, 1), got {p_transition}")

    p_correct = predict_correct_probability(prior_mastery, p_guess, p_slip)
    if is_correct:
        posterior = posterior_given_correct(prior_mastery, p_guess, p_slip)
    else:
        posterior = posterior_given_incorrect(prior_mastery, p_guess, p_slip)

    next_m = apply_learning_transition(posterior, p_transition)
    return BKTUpdateResult(
        prior_mastery=prior_mastery,
        predicted_p_correct=p_correct,
        is_correct=is_correct,
        posterior_mastery=posterior,
        next_mastery=next_m,
        p_transition=p_transition,
        p_guess=p_guess,
        p_slip=p_slip,
    )


def classify_mastery_level(mastery: float) -> str:
    """Human-readable mastery band for student and teacher dashboards."""
    if mastery >= 0.80:
        return "mastered"
    if mastery >= 0.55:
        return "developing"
    return "needs_support"
