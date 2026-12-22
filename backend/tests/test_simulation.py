"""Unit tests for the synthetic evaluation & simulation module."""

from app.intelligence.simulation import run_simulation


def test_simulation_returns_labeled_results_for_all_three_strategies():
    report = run_simulation(num_students=30, max_questions=12, seed=42)
    assert report.is_simulation is True
    assert "simulation" in report.disclaimer.lower()
    strategies = {r.strategy for r in report.results}
    assert strategies == {"random", "fixed", "adaptive"}

    for metric in report.results:
        assert 0.0 <= metric.mastery_mae <= 1.0
        assert 0.0 <= metric.mastery_rmse <= 1.0
        assert 1.0 <= metric.avg_questions_needed <= 12.0
        assert 0.0 <= metric.prediction_accuracy <= 1.0
        assert 0.0 <= metric.misconception_precision <= 1.0
        assert 0.0 <= metric.misconception_recall <= 1.0
        assert len(metric.mae_curve) == 12


def test_simulation_is_reproducible_with_same_seed():
    r1 = run_simulation(num_students=20, max_questions=10, seed=123)
    r2 = run_simulation(num_students=20, max_questions=10, seed=123)
    assert r1.results == r2.results
