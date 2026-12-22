"""Public/authenticated subjects and topics listing endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.services.analytics_service import list_active_subjects

router = APIRouter(prefix="/subjects", tags=["Subjects"])


@router.get("")
def get_subjects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return all active subjects with their topics and concept/question counts."""
    return list_active_subjects(db)
