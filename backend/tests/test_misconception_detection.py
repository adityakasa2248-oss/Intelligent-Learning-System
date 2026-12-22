"""Unit tests for misconception detection."""

from app.intelligence.misconception_detection import ResponseObservation, detect_misconceptions


def test_single_error_is_marked_possible_not_proven():
    obs = [
        ResponseObservation(
            question_id=1,
            concept_id=1,
            concept_name="Fraction Addition",
            is_correct=False,
            selected_misconception_code="FA_ADD_NUM_DEN",
            selected_misconception_name="Adds numerators and denominators directly",
            available_misconception_codes=("FA_ADD_NUM_DEN", "FA_NO_SCALE_NUM"),
        )
    ]
    findings = detect_misconceptions(obs)
    assert len(findings) == 1
    assert findings[0].status == "possible"
    assert "does not prove" in findings[0].interpretation.lower()
    assert findings[0].evidence_score < 0.5


def test_repeated_errors_escalate_to_repeated_pattern():
    obs = [
        ResponseObservation(
            question_id=i,
            concept_id=1,
            concept_name="Fraction Addition",
            is_correct=False,
            selected_misconception_code="FA_ADD_NUM_DEN",
            selected_misconception_name="Adds numerators and denominators directly",
            available_misconception_codes=("FA_ADD_NUM_DEN", "FA_NO_SCALE_NUM"),
        )
        for i in (1, 2, 3)
    ]
    findings = detect_misconceptions(obs)
    assert len(findings) == 1
    assert findings[0].status == "repeated_pattern"
    assert findings[0].occurrence_count == 3
    assert findings[0].opportunity_count == 3
    assert findings[0].evidence_score > 0.7


def test_correct_answers_produce_no_misconceptions():
    obs = [
        ResponseObservation(
            question_id=1,
            concept_id=1,
            concept_name="Fraction Addition",
            is_correct=True,
            available_misconception_codes=("FA_ADD_NUM_DEN",),
        )
    ]
    assert detect_misconceptions(obs) == []
