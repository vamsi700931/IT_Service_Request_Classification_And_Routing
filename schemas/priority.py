from pydantic import BaseModel, Field, model_validator

from schemas.common import (
    Priority,
    BusinessImpact,
    Urgency,
)
from schemas.extractor import WorkaroundAvailability


class PriorityInput(BaseModel):
    request_id: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^REQ-[A-Za-z0-9-]+$"
    )

    business_impact: BusinessImpact | None = None

    urgency: Urgency | None = None

    affected_users: int | None = Field(
        default=None,
        ge=1,
        le=100000
    )

    critical_service_affected: bool | None = None

    workaround_available: WorkaroundAvailability = (
        WorkaroundAvailability.UNKNOWN
    )


class PriorityOutput(BaseModel):
    request_id: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^REQ-[A-Za-z0-9-]+$"
    )

    priority: Priority

    rationale: str = Field(
        min_length=20,
        max_length=500
    )

    escalation_required: bool

    confidence: float = Field(
        ge=0.0,
        le=1.0
    )

    @model_validator(mode="after")
    def validate_escalation_requirement(self):
        if self.priority in (Priority.P1, Priority.P2):
            if not self.escalation_required:
                raise ValueError(
                    f"{self.priority.value} requests must require escalation"
                )

        elif self.escalation_required:
            raise ValueError(
                f"{self.priority.value} requests must not require escalation"
            )

        return self