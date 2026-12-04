from pydantic import BaseModel, Field, model_validator

from schemas.common import (
    IssueCategory,
    Priority,
    SupportTeam,
    EscalationRecipient,
)


class RecommenderInput(BaseModel):
    request_id: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^REQ-[A-Za-z0-9-]+$"
    )

    category: IssueCategory

    priority: Priority

    summary: str = Field(
        min_length=10,
        max_length=500
    )

    escalation_required: bool


class RecommenderOutput(BaseModel):
    request_id: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^REQ-[A-Za-z0-9-]+$"
    )

    assigned_team: SupportTeam

    recommended_action: str = Field(
        min_length=20,
        max_length=500
    )

    escalation_recipient: EscalationRecipient

    escalation_required: bool

    confidence: float = Field(
        ge=0.0,
        le=1.0
    )

    @model_validator(mode="after")
    def validate_escalation_recipient(self):
        if (
                self.escalation_required
                and self.escalation_recipient == EscalationRecipient.NONE
        ):
            raise ValueError(
                "An escalation recipient is required "
                "when escalation is required"
            )

        if (
                not self.escalation_required
                and self.escalation_recipient != EscalationRecipient.NONE
        ):
            raise ValueError(
                "An escalation recipient must be None "
                "when escalation is not required"
            )

        return self