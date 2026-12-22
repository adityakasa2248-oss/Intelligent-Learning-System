"""Simulation and evaluation module for comparing question-selection strategies.

IMPORTANT: All outputs produced by this module are SYNTHETIC SIMULATION RESULTS
generated from simulated students with hidden ground-truth mastery states.
They must never be represented as empirical experiments on real students.

Compares three strategies using identical simulated students and item pools:
  1. random   - uniform random selection among unused questions
  2. fixed    - predetermined easy-to-hard ordering
  3. adaptive - Expected Information Gain (EIG) maximization

Metrics reported:
  - Mastery estimation MAE (Mean Absolute Error) and RMSE vs hidden truth
  - Average questions needed to reach mastery confidence threshold (|error| or entropy)
  - Response prediction accuracy and Brier score
  - Misconception detection precision and recall
"""

import random
from collections import defaultdict
from dataclasses import dataclass

from app.intelligence.adaptive_selector import CandidateQuestion, select_next_question
from app.intelligence.bkt import update_mastery
from app.intelligence.information_gain import binary_entropy
from app.intelligence.misconception_detection import ResponseObservation, detect_misconceptions
from app.intelligence.response_prediction import predict_correct_probability


@dataclass(frozen=True)
class SimulatedQuestion:
    question_id: int
    code: str
    concept_id: int
    concept_name: str
    difficulty: int
    p_guess: float
    p_slip: float
    p_transition: float
    distractor_misconceptions: tuple[str, ...]

    def to_candidate(self) -> CandidateQuestion:
        return CandidateQuestion(
            question_id=self.question_id,
            code=self.code,
            concept_id=self.concept_id,
            concept_name=self.concept_name,
            difficulty=self.difficulty,
            p_guess=self.p_guess,
            p_slip=self.p_slip,
            p_transition=self.p_transition,
        )


@dataclass(frozen=True)
class SimulatedConcept:
    concept_id: int
    name: str
    p_l0: float
    p_t: float
    p_g: float
    p_s: float
    misconception_codes: tuple[str, ...]


@dataclass(frozen=True)
class StrategyMetrics:
    strategy: str
    students_simulated: int
    max_questions: int
    mastery_mae: float
    mastery_rmse: float
    avg_questions_needed: float
    prediction_accuracy: float
    brier_score: float
    misconception_precision: float
    misconception_recall: float
    mae_curve: list[dict[str, float]]


@dataclass(frozen=True)
class SimulationReport:
    is_simulation: bool
    disclaimer: str
    seed: int
    num_students: int
    max_questions: int
    convergence_entropy_threshold: float
    results: list[StrategyMetrics]


def _default_synthetic_domain() -> tuple[list[SimulatedConcept], list[SimulatedQuestion]]:
    """Fallback synthetic domain matching the 6 mathematics concepts (6 items each = 36)."""
    concept_specs = [
        (1, "Fraction Addition", 0.35, 0.12, 0.20, 0.08, ("M_FA_ADD_DEN", "M_FA_NO_SCALE")),
        (2, "Fraction Subtraction", 0.32, 0.12, 0.20, 0.09, ("M_FS_SUB_DEN", "M_FS_REV_SUB")),
        (3, "Multiplication", 0.45, 0.14, 0.18, 0.07, ("M_MUL_PLACE", "M_MUL_ADD_INSTEAD")),
        (4, "Division", 0.38, 0.12, 0.20, 0.09, ("M_DIV_REM", "M_DIV_REV_OP")),
        (5, "Fractions of Quantities", 0.30, 0.12, 0.20, 0.10, ("M_FQ_DIV_ONLY", "M_FQ_MUL_DEN")),
        (6, "Basic Algebra", 0.34, 0.13, 0.19, 0.09, ("M_ALG_SIGN", "M_ALG_COMBINE")),
    ]
    concepts: list[SimulatedConcept] = []
    questions: list[SimulatedQuestion] = []
    qid = 1
    for cid, name, l0, pt, pg, ps, miscs in concept_specs:
        concepts.append(SimulatedConcept(cid, name, l0, pt, pg, ps, miscs))
        # Vary difficulty & guess/slip parameters consistently across 6 items per concept
        item_profiles = [
            (1, max(0.15, pg), max(0.05, ps - 0.02)),
            (1, max(0.12, pg - 0.02), max(0.05, ps - 0.01)),
            (2, max(0.10, pg - 0.03), ps),
            (2, max(0.10, pg - 0.04), min(0.18, ps + 0.01)),
            (3, max(0.08, pg - 0.05), min(0.20, ps + 0.02)),
            (3, max(0.08, pg - 0.06), min(0.22, ps + 0.03)),
        ]
        for idx, (diff, g, s) in enumerate(item_profiles, start=1):
            questions.append(
                SimulatedQuestion(
                    question_id=qid,
                    code=f"SIM_C{cid}_Q{idx}",
                    concept_id=cid,
                    concept_name=name,
                    difficulty=diff,
                    p_guess=round(g, 3),
                    p_slip=round(s, 3),
                    p_transition=pt,
                    distractor_misconceptions=miscs,
                )
            )
            qid += 1
    return concepts, questions


def run_simulation(
    num_students: int = 80,
    max_questions: int = 18,
    seed: int = 42,
    convergence_entropy_threshold: float = 0.55,
    concepts: list[SimulatedConcept] | None = None,
    questions: list[SimulatedQuestion] | None = None,
) -> SimulationReport:
    """Run controlled Monte Carlo simulation comparing random, fixed, and adaptive strategies."""
    if num_students < 1 or num_students > 500:
        raise ValueError("num_students must be between 1 and 500")
    if max_questions < 1 or max_questions > 36:
        raise ValueError("max_questions must be between 1 and 36")

    if concepts is None or questions is None:
        concepts, questions = _default_synthetic_domain()

    candidate_questions = [q.to_candidate() for q in questions]
    q_by_id = {q.question_id: q for q in questions}
    concept_map = {c.concept_id: c for c in concepts}

    # Generate identical cohort of simulated students with hidden mastery states
    cohort_rng = random.Random(seed)
    simulated_students: list[tuple[dict[int, bool], set[str]]] = []
    for _ in range(num_students):
        hidden_mastery: dict[int, bool] = {}
        true_misconceptions: set[str] = set()
        for c in concepts:
            # Sample realistic mixed strengths & weaknesses per student
            mastered = cohort_rng.random() < c.p_l0
            hidden_mastery[c.concept_id] = mastered
            if not mastered and c.misconception_codes:
                # Assign a dominant misconception for each unmastered concept
                true_misconceptions.add(cohort_rng.choice(c.misconception_codes))
        simulated_students.append((hidden_mastery, true_misconceptions))

    strategy_results: list[StrategyMetrics] = []

    for strategy_idx, strategy in enumerate(("random", "fixed", "adaptive")):
        sim_rng = random.Random(seed + 1000 * (strategy_idx + 1))

        all_abs_errors: list[float] = []
        all_sq_errors: list[float] = []
        step_abs_errors: dict[int, list[float]] = defaultdict(list)
        questions_needed_list: list[int] = []

        total_predictions = 0
        correct_predictions = 0
        brier_sum = 0.0

        tp = 0
        fp = 0
        fn = 0

        for hidden_mastery, true_misconceptions in simulated_students:
            est_mastery = {c.concept_id: c.p_l0 for c in concepts}
            used_ids: set[int] = set()
            concept_counts: dict[int, int] = defaultdict(int)
            observations: list[ResponseObservation] = []
            # Copy mutable hidden mastery so simulated student can learn with P(T)
            true_state = dict(hidden_mastery)
            converged_at: int | None = None

            actual_steps = min(max_questions, len(candidate_questions))
            for step in range(1, actual_steps + 1):
                decision = select_next_question(
                    all_questions=candidate_questions,
                    used_question_ids=used_ids,
                    mastery_by_concept=est_mastery,
                    strategy=strategy,
                    concept_counts_in_session=concept_counts,
                    rng=sim_rng,
                )
                if decision is None:
                    break

                q = q_by_id[decision.question.question_id]
                used_ids.add(q.question_id)
                concept_counts[q.concept_id] += 1

                # Prediction before observing response
                pred_p = predict_correct_probability(
                    est_mastery[q.concept_id], q.p_guess, q.p_slip
                )

                # Simulate student response from hidden ground-truth mastery
                has_mastery = true_state[q.concept_id]
                true_p_correct = (1.0 - q.p_slip) if has_mastery else q.p_guess
                is_correct = sim_rng.random() < true_p_correct

                # Evaluate prediction accuracy & Brier score
                total_predictions += 1
                if (pred_p >= 0.5) == is_correct:
                    correct_predictions += 1
                outcome = 1.0 if is_correct else 0.0
                brier_sum += (pred_p - outcome) ** 2

                # Determine misconception tag if incorrect
                selected_misc: str | None = None
                if not is_correct and q.distractor_misconceptions:
                    # Student with a true misconception chooses it with 75% probability
                    matching = [m for m in q.distractor_misconceptions if m in true_misconceptions]
                    if matching and sim_rng.random() < 0.75:
                        selected_misc = matching[0]
                    else:
                        selected_misc = sim_rng.choice(q.distractor_misconceptions)

                observations.append(
                    ResponseObservation(
                        question_id=q.question_id,
                        concept_id=q.concept_id,
                        concept_name=q.concept_name,
                        is_correct=is_correct,
                        selected_misconception_code=selected_misc,
                        selected_misconception_name=selected_misc,
                        available_misconception_codes=q.distractor_misconceptions,
                    )
                )

                # Update BKT mastery estimate
                update = update_mastery(
                    prior_mastery=est_mastery[q.concept_id],
                    is_correct=is_correct,
                    p_transition=q.p_transition,
                    p_guess=q.p_guess,
                    p_slip=q.p_slip,
                )
                est_mastery[q.concept_id] = update.next_mastery

                # Apply hidden learning transition for simulated student
                if not has_mastery and sim_rng.random() < concept_map[q.concept_id].p_t:
                    true_state[q.concept_id] = True

                # Track MAE at this step
                step_err = sum(
                    abs(est_mastery[cid] - (1.0 if true_state[cid] else 0.0))
                    for cid in concept_map
                ) / len(concept_map)
                step_abs_errors[step].append(step_err)

                # Track when average posterior entropy drops below confidence threshold
                avg_entropy = sum(binary_entropy(est_mastery[cid]) for cid in concept_map) / len(
                    concept_map
                )
                if converged_at is None and avg_entropy <= convergence_entropy_threshold:
                    converged_at = step

            questions_needed_list.append(converged_at if converged_at is not None else actual_steps)

            # Final mastery estimation error across all concepts
            for cid in concept_map:
                truth = 1.0 if true_state[cid] else 0.0
                err = est_mastery[cid] - truth
                all_abs_errors.append(abs(err))
                all_sq_errors.append(err * err)

            # Evaluate misconception detection precision & recall
            findings = detect_misconceptions(observations)
            predicted_miscs = {f.code for f in findings}
            tp += len(predicted_miscs & true_misconceptions)
            fp += len(predicted_miscs - true_misconceptions)
            fn += len(true_misconceptions - predicted_miscs)

        mae = sum(all_abs_errors) / max(len(all_abs_errors), 1)
        rmse = (sum(all_sq_errors) / max(len(all_sq_errors), 1)) ** 0.5
        avg_q = sum(questions_needed_list) / max(len(questions_needed_list), 1)
        pred_acc = correct_predictions / max(total_predictions, 1)
        brier = brier_sum / max(total_predictions, 1)
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

        mae_curve = [
            {
                "step": float(step),
                "mae": round(sum(errs) / len(errs), 4),
            }
            for step, errs in sorted(step_abs_errors.items())
        ]

        strategy_results.append(
            StrategyMetrics(
                strategy=strategy,
                students_simulated=num_students,
                max_questions=max_questions,
                mastery_mae=round(mae, 4),
                mastery_rmse=round(rmse, 4),
                avg_questions_needed=round(avg_q, 2),
                prediction_accuracy=round(pred_acc, 4),
                brier_score=round(brier, 4),
                misconception_precision=round(precision, 4),
                misconception_recall=round(recall, 4),
                mae_curve=mae_curve,
            )
        )

    return SimulationReport(
        is_simulation=True,
        disclaimer=(
            "SIMULATION RESULTS ONLY: These metrics come from synthetic simulated students with "
            "hidden ground-truth mastery states. They do NOT represent empirical results from real students."
        ),
        seed=seed,
        num_students=num_students,
        max_questions=max_questions,
        convergence_entropy_threshold=convergence_entropy_threshold,
        results=strategy_results,
    )
