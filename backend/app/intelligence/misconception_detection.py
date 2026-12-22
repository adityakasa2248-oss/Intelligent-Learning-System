"""Misconception detection module.

Detects *possible* misconceptions from wrong answer options and repeated error patterns.
Importantly, a single incorrect response never conclusively proves a misconception;
confidence labels explicitly reflect accumulated evidence across responses.
"""

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class ResponseObservation:
    """Lightweight response record used by the misconception detector."""

    question_id: int
    concept_id: int
    concept_name: str
    is_correct: bool
    selected_misconception_code: str | None = None
    selected_misconception_name: str | None = None
    selected_misconception_description: str | None = None
    remediation_hint: str = ""
    # All misconception codes that existed as distractors on this question
    available_misconception_codes: tuple[str, ...] = ()


@dataclass(frozen=True)
class MisconceptionFinding:
    """Aggregated misconception hypothesis with calibrated confidence."""

    code: str
    name: str
    description: str
    remediation_hint: str
    concept_id: int
    concept_name: str
    occurrence_count: int
    opportunity_count: int
    error_rate: float
    evidence_score: float
    status: str  # "possible" | "emerging" | "repeated_pattern"
    interpretation: str


def _classify_evidence(occurrences: int, opportunities: int) -> tuple[str, str, float]:
    """Classify misconception evidence without overclaiming certainty from a single error."""
    safe_opp = max(opportunities, occurrences, 1)
    # Beta(1, 2) smoothed frequency avoids claiming 100% certainty from 1/1 observation
    smoothed_rate = (occurrences + 0.5) / (safe_opp + 1.5)
    # Weight also grows gently with number of independent observations
    repeat_factor = min(1.0, 0.45 + 0.25 * (occurrences - 1))
    evidence_score = round(min(0.95, smoothed_rate * repeat_factor + 0.1 * min(occurrences, 3)), 4)

    if occurrences >= 3 or (occurrences >= 2 and (occurrences / safe_opp) >= 0.5):
        if occurrences >= 3:
            return (
                "repeated_pattern",
                (
                    f"Repeated error pattern observed {occurrences} times across {safe_opp} "
                    f"related opportunities. Strongly suggests targeted review is helpful."
                ),
                evidence_score,
            )
        return (
            "emerging",
            (
                f"Emerging pattern observed {occurrences} times across {safe_opp} related "
                f"opportunities. Worth reviewing before assuming mastery."
            ),
            evidence_score,
        )
    if occurrences == 2:
        return (
            "emerging",
            (
                f"Emerging pattern observed {occurrences} times across {safe_opp} related "
                f"opportunities. Further evidence will help confirm."
            ),
            evidence_score,
        )
    return (
        "possible",
        (
            f"Possible misconception indicator (1 occurrence out of {safe_opp} opportunity). "
            f"A single incorrect answer does not prove a misconception — it could be a slip."
        ),
        min(evidence_score, 0.45),
    )


def detect_misconceptions(observations: Iterable[ResponseObservation]) -> list[MisconceptionFinding]:
    """Analyze a student's response history and rank possible misconceptions by evidence."""
    occurrences: dict[str, int] = defaultdict(int)
    opportunities: dict[str, int] = defaultdict(int)
    metadata: dict[str, tuple[str, str, str, int, str]] = {}

    for obs in observations:
        seen_in_question = set(obs.available_misconception_codes)
        if obs.selected_misconception_code:
            seen_in_question.add(obs.selected_misconception_code)

        for code in seen_in_question:
            opportunities[code] += 1

        if (not obs.is_correct) and obs.selected_misconception_code:
            code = obs.selected_misconception_code
            occurrences[code] += 1
            if code not in metadata:
                metadata[code] = (
                    obs.selected_misconception_name or code,
                    obs.selected_misconception_description or "",
                    obs.remediation_hint or "",
                    obs.concept_id,
                    obs.concept_name,
                )

    findings: list[MisconceptionFinding] = []
    for code, count in occurrences.items():
        if count <= 0:
            continue
        name, description, hint, concept_id, concept_name = metadata[code]
        opp = max(opportunities[code], count)
        status, interpretation, score = _classify_evidence(count, opp)
        findings.append(
            MisconceptionFinding(
                code=code,
                name=name,
                description=description,
                remediation_hint=hint,
                concept_id=concept_id,
                concept_name=concept_name,
                occurrence_count=count,
                opportunity_count=opp,
                error_rate=round(count / opp, 4),
                evidence_score=score,
                status=status,
                interpretation=interpretation,
            )
        )

    findings.sort(
        key=lambda f: (f.evidence_score, f.occurrence_count, f.error_rate, f.code),
        reverse=True,
    )
    return findings
