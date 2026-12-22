"""Simulation and strategy evaluation endpoints."""

from dataclasses import asdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_teacher
from app.database.session import get_db
from app.intelligence.simulation import run_simulation
from app.models.user import Teacher
from app.schemas.teacher import SimulationReportOut, SimulationRequest
from app.services.assessment_service import load_simulation_domain_from_db

router = APIRouter(prefix="/evaluation", tags=["Simulation & Evaluation"])


@router.post("/simulate", response_model=SimulationReportOut)
def run_evaluation_simulation(
    payload: SimulationRequest,
    teacher: Teacher = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict:
    """Run synthetic simulation comparing Random, Fixed, and Adaptive (EIG) strategies.

    All results are strictly synthetic simulation outputs.
    """
    concepts = None
    questions = None
    if payload.use_database_bank:
        loaded = load_simulation_domain_from_db(db, subject_id=payload.subject_id)
        if loaded is not None:
            concepts, questions = loaded

    report = run_simulation(
        num_students=payload.num_students,
        max_questions=payload.max_questions,
        seed=payload.seed,
        convergence_entropy_threshold=payload.convergence_entropy_threshold,
        concepts=concepts,
        questions=questions,
    )
    return asdict(report)
