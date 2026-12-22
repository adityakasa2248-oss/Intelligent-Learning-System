"""Teacher analytics, multi-subject student profiles, and simulation Pydantic schemas."""

from pydantic import BaseModel, Field

from app.schemas.assessment import ConceptMasteryOut, MisconceptionFindingOut


class TeacherOverviewOut(BaseModel):
    total_students: int
    total_subjects: int
    completed_assessments: int
    in_progress_assessments: int
    total_responses: int
    overall_average_mastery: float
    average_score_percent: float
    approval_counts: dict = Field(default_factory=dict)
    students_requiring_attention: list[dict]
    subject_performance_summary: list[dict]
    ai_analytics: dict = Field(default_factory=dict)
    concept_mastery_avg: list[dict]
    weak_concepts: list[dict]
    common_misconceptions: list[dict]
    student_performance: list[dict]


class SubjectReportForTeacherOut(BaseModel):
    subject_id: int
    subject_code: str
    subject_name: str
    accent_color: str
    attempted: bool
    estimated_mastery: float
    questions_attempted: int
    correct_count: int
    incorrect_count: int
    accuracy_percent: float
    completed_assessments: int
    current_cycle: int = 1
    attempted_in_cycle: int = 0
    approved_pool_size: int = 0
    remaining_in_cycle: int = 0
    total_historical_attempts: int = 0
    topics_attempted: list[dict]
    concepts_mastered: list[ConceptMasteryOut]
    weak_concepts: list[ConceptMasteryOut]
    all_concepts: list[ConceptMasteryOut]
    assessment_dates: list[str]
    mastery_progression: list[dict]
    misconceptions: list[MisconceptionFindingOut]
    adaptive_question_history: list[dict]


class StudentDetailOut(BaseModel):
    student_id: int
    student_code: str
    email: str = ""
    full_name: str
    grade_level: str
    completed_assessments: int
    total_responses: int
    correct_count: int = 0
    incorrect_count: int = 0
    overall_accuracy_percent: float
    average_mastery: float
    subjects_attempted_count: int = 0
    topic_performance: list[dict] = Field(default_factory=list)
    ai_generated_summary: dict = Field(default_factory=dict)
    ai_generated_questions: list[dict] = Field(default_factory=list)
    mastery: list[ConceptMasteryOut]
    weak_concepts: list[ConceptMasteryOut]
    misconceptions: list[MisconceptionFindingOut]
    sessions: list[dict]
    mastery_timeline: list[dict]
    subject_reports: list[SubjectReportForTeacherOut] = Field(default_factory=list)
    bkt_parameters: list[dict] = Field(default_factory=list)
    prediction_summary: dict = Field(default_factory=dict)
    information_gain_summary: dict = Field(default_factory=dict)
    full_response_trace: list[dict] = Field(default_factory=list)


class AllStudentReportsOut(BaseModel):
    generated_at: str
    total_students: int
    reports: list[StudentDetailOut]


class SimulationRequest(BaseModel):
    num_students: int = Field(default=80, ge=10, le=300)
    max_questions: int = Field(default=18, ge=6, le=36)
    seed: int = Field(default=42, ge=1, le=999999)
    convergence_entropy_threshold: float = Field(default=0.55, ge=0.1, le=0.95)
    use_database_bank: bool = Field(default=True)
    subject_id: int | None = None


class StrategyMetricsOut(BaseModel):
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


class SimulationReportOut(BaseModel):
    is_simulation: bool
    disclaimer: str
    seed: int
    num_students: int
    max_questions: int
    convergence_entropy_threshold: float
    results: list[StrategyMetricsOut]


class QuestionReviewRequest(BaseModel):
    approval_status: str = Field(..., pattern="^(approved|pending|rejected)$")
    review_note: str | None = Field(default=None, max_length=500)


class GenerateQuestionsRequest(BaseModel):
    subject_id: int
    concept_id: int | None = None
    count: int = Field(default=1, ge=1, le=3)


class TeacherQuestionsResponseOut(BaseModel):
    counts: dict
    by_subject: list[dict]
    total_matching: int
    returned_count: int
    questions: list[dict]


class GenerateQuestionsResponseOut(BaseModel):
    requested_count: int
    generated_count: int
    approval_status: str
    questions: list[dict]


class TeacherCyclesResponseOut(BaseModel):
    total_students: int
    subjects: list[dict]
    students: list[dict]
