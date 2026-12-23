"""Authentication and user profile Pydantic schemas (simple username/email + password)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=2, max_length=255, description="Username or email address")
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    role: Literal["student", "teacher"] = "student"
    grade_level: str = Field(default="Grade 6-8", max_length=50)
    learning_goal: str | None = Field(default=None, max_length=255)
    department: str = Field(default="Mathematics", max_length=100)
    consent_given: bool = True


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=1, max_length=255, description="Username or email address")
    password: str = Field(..., min_length=1, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    grade_level: str | None = Field(default=None, max_length=50)
    learning_goal: str | None = Field(default=None, max_length=255)


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str
    consent_given: bool
    consent_at: datetime | None = None
    created_at: datetime
    student_id: int | None = None
    student_code: str | None = None
    grade_level: str | None = None
    learning_goal: str | None = None
    teacher_id: int | None = None
    employee_code: str | None = None
    department: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserProfileResponse
