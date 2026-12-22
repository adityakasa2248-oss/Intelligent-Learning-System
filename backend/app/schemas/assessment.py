"""Assessment, multi-subject mastery, and adaptive selection Pydantic schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class AnswerOptionOut(BaseModel):
    id: int
    label: str
    text: str


class SelectionInsightOut(BaseModel):
    step_number: int
    strategy: str
    predicted_p_correct: float
    current_entropy: float
    expected_posterior_entropy: float
    eig: float
    mastery_at_selection: float
    candidate_count: int
    selection_reason: str


class QuestionOut(BaseModel):
    id: int
    code: str
    subject_id: int
    subject_code: str
    subject_name: str
    topic_id: int
    topic_name: str
    concept_id: int
    concept_code: str
    concept_name: str
    prompt: str
    difficulty: int
    is_ai_generated: bool = False
    generation_source: str = "seed"
    generation_id: str | None = None
    is_validated: bool = True
    options: list[AnswerOptionOut]
    selection: SelectionInsightOut


class ConceptMasteryOut(BaseModel):
    concept_id: int
    concept_code: str
    concept_name: str
    subject_id: int
    subject_code: str
    subject_name: str
    topic_id: int
    topic_name: str
    mastery_probability: float
    level: str  # mastered | developing | needs_support
    attempts_count: int
    correct_count: int
    accuracy_percent: float


class MisconceptionFindingOut(BaseModel):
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
    status: str  # possible | emerging | repeated_pattern
    interpretation: str


class SubjectSummaryCardOut(BaseModel):
    subject_id: int
    subject_code: str
    subject_name: str
    description: str
    accent_color: str
    topics_count: int
    concepts_count: int
    questions_count: int
    average_mastery: float
    attempts_count: int
    correct_count: int
    accuracy_percent: float
    completed_assessments: int
    active_session_id: int | None = None
    active_session_progress: str | None = None
    weak_concepts_count: int
    mastered_concepts_count: int
    current_cycle: int = 1
    attempted_in_cycle: int = 0
    approved_pool_size: int = 0
    remaining_in_cycle: int = 0


class SubjectDetailForStudentOut(BaseModel):
    subject_id: int
    subject_code: str
    subject_name: str
    description: str
    accent_color: str
    average_mastery: float
    overall_accuracy_percent: float
    total_responses: int
    completed_assessments: int
    active_session_id: int | None = None
    current_cycle: int = 1
    attempted_in_cycle: int = 0
    approved_pool_size: int = 0
    remaining_in_cycle: int = 0
    topics: list[dict]
    mastery: list[ConceptMasteryOut]
    strengths: list[ConceptMasteryOut]
    weak_concepts: list[ConceptMasteryOut]
    misconceptions: list[MisconceptionFindingOut]
    sessions: list[dict]


class StartAssessmentRequest(BaseModel):
    subject_id: int | None = None
    subject_code: str | None = None
    mode: Literal["adaptive", "fixed", "random"] = "adaptive"
    max_questions: int = Field(default=12, ge=3, le=40)


class AssessmentSessionOut(BaseModel):
    id: int
    subject_id: int
    subject_code: str
    subject_name: str
    status: str
    mode: str
    max_questions: int
    total_questions: int
    correct_count: int
    started_at: datetime
    completed_at: datetime | None = None
    current_question: QuestionOut | None = None
    mastery: list[ConceptMasteryOut]
    current_cycle: int = 1
    attempted_in_cycle: int = 0
    approved_pool_size: int = 0
    remaining_in_cycle: int = 0
    cycle_advanced: bool = False


class SubmitAnswerRequest(BaseModel):
    question_id: int
    selected_option_id: int
    response_time_ms: int | None = Field(default=None, ge=0, le=3600000)


class AnswerFeedbackOut(BaseModel):
    question_id: int
    is_correct: bool
    correct_option_id: int
    correct_option_label: str
    correct_option_text: str
    selected_option_feedback: str
    explanation: str
    possible_misconception_code: str | None = None
    possible_misconception_name: str | None = None
    misconception_note: str | None = None
    prior_mastery: float
    posterior_mastery: float
    next_mastery: float
    predicted_p_correct: float


class SubmitAnswerResponse(BaseModel):
    session_id: int
    subject_id: int
    subject_name: str
    session_status: str
    questions_answered: int
    max_questions: int
    correct_count: int
    feedback: AnswerFeedbackOut
    mastery: list[ConceptMasteryOut]
    next_question: QuestionOut | None = None
    misconceptions: list[MisconceptionFindingOut]
    ai_questions_generated_this_step: int = 0
    ai_generation_enabled: bool = False
    current_cycle: int = 1
    attempted_in_cycle: int = 0
    approved_pool_size: int = 0
    remaining_in_cycle: int = 0
    cycle_advanced: bool = False


class AssessmentSummaryOut(BaseModel):
    id: int
    subject_id: int
    subject_code: str
    subject_name: str
    status: str
    mode: str
    max_questions: int
    total_questions: int
    correct_count: int
    score_percent: float
    started_at: datetime
    completed_at: datetime | None = None
    mastery: list[ConceptMasteryOut]
    weak_concepts: list[ConceptMasteryOut]
    strong_concepts: list[ConceptMasteryOut]
    misconceptions: list[MisconceptionFindingOut]
    selection_history: list[dict]


class StudentDashboardOut(BaseModel):
    student_id: int
    student_code: str
    full_name: str
    grade_level: str
    learning_goal: str | None = None
    active_session_id: int | None = None
    completed_assessments: int
    total_responses: int
    overall_accuracy_percent: float
    average_mastery: float
    subjects_attempted: int
    subjects: list[SubjectSummaryCardOut]
    mastery: list[ConceptMasteryOut]
    weak_concepts: list[ConceptMasteryOut]
    misconceptions: list[MisconceptionFindingOut]
    recent_sessions: list[dict]
