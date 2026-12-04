
from enum import Enum

from pydantic import BaseModel, Field, field_validator

from schemas.common import BusinessImpact, Urgency


class WorkaroundAvailability(str, Enum):
    YES = "YES"
    NO = "NO"
    UNKNOWN = "UNKNOWN"


class ExtractorInput(BaseModel):
    request_id: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^REQ-[A-Za-z0-9-]+$"
    )
    request_text: str = Field(
        min_length=10,
        max_length=10000,
        description="Original employee IT support request"
    )

    @field_validator("request_text")
    @classmethod
    def request_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Request text cannot be blank")
        return value


class ExtractorOutput(BaseModel):
    request_id: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^REQ-[A-Za-z0-9-]+$"
    )
    summary: str = Field(min_length=10, max_length=500)
    affected_service: str | None = Field(default=None, max_length=150)
    symptoms: list[str] = Field(default_factory=list, max_length=10)
    affected_users: int | None = Field(default=None, ge=1, le=100000)
    business_impact: BusinessImpact | None = None
    urgency: Urgency | None = None
    critical_service_affected: bool | None = None
    workaround_available: WorkaroundAvailability = WorkaroundAvailability.UNKNOWN
    missing_information: list[str] = Field(default_factory=list, max_length=10)
