"""Independent Python Adaptive Intelligence Engine for PS-4."""

from app.intelligence.adaptive_selector import (
    CandidateQuestion,
    SelectionDecision,
    filter_unused_questions,
    rank_candidates_by_eig,
    select_next_question,
)
from app.intelligence.bkt import (
    BKTParameters,
    BKTUpdateResult,
    apply_learning_transition,
    classify_mastery_level,
    posterior_given_correct,
    posterior_given_incorrect,
    update_mastery,
)
from app.intelligence.information_gain import (
    EIGCalculation,
    binary_entropy,
    calculate_expected_information_gain,
)
from app.intelligence.misconception_detection import (
    MisconceptionFinding,
    ResponseObservation,
    detect_misconceptions,
)
from app.intelligence.response_prediction import (
    ResponsePrediction,
    predict_correct_probability,
    predict_response,
)
from app.intelligence.simulation import (
    SimulatedConcept,
    SimulatedQuestion,
    SimulationReport,
    StrategyMetrics,
    run_simulation,
)

__all__ = [
    "BKTParameters",
    "BKTUpdateResult",
    "CandidateQuestion",
    "EIGCalculation",
    "MisconceptionFinding",
    "ResponseObservation",
    "ResponsePrediction",
    "SelectionDecision",
    "SimulatedConcept",
    "SimulatedQuestion",
    "SimulationReport",
    "StrategyMetrics",
    "apply_learning_transition",
    "binary_entropy",
    "calculate_expected_information_gain",
    "classify_mastery_level",
    "detect_misconceptions",
    "filter_unused_questions",
    "posterior_given_correct",
    "posterior_given_incorrect",
    "predict_correct_probability",
    "predict_response",
    "rank_candidates_by_eig",
    "run_simulation",
    "select_next_question",
    "update_mastery",
]
