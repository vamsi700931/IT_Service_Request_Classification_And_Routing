from pydantic import BaseModel, Field, model_validator

from schemas.common import IssueCategory, RequestScope, BusinessImpact


class ClassifierInput(BaseModel):
    request_id: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^REQ-[A-Za-z0-9-]+$"
    )

    summary: str = Field(
        min_length=10,
        max_length=500
    )

    affected_service: str | None = Field(
        default=None,
        max_length=150
    )

    symptoms: list[str] = Field(
        default_factory=list,
        max_length=10
    )

    business_impact: BusinessImpact | None = None


class ClassifierOutput(BaseModel):
    request_id: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^REQ-[A-Za-z0-9-]+$"
    )

    category: IssueCategory

    scope: RequestScope

    confidence: float = Field(
        ge=0.0,
        le=1.0
    )

    rationale: str = Field(
        min_length=20,
        max_length=500
    )

    clarification_question: str | None = Field(
        default=None,
        max_length=500
    )

    @model_validator(mode="after")
    def validate_clarification_requirement(self):
        if self.scope == RequestScope.NEEDS_CLARIFICATION:
            if (
                self.clarification_question is None
                or not self.clarification_question.strip()
            ):
                raise ValueError(
                    "A non-empty clarification question is required "
                    "when the request needs clarification"
                )

        elif self.clarification_question is not None:
            raise ValueError(
                "A clarification question should only be provided "
                "when the request needs clarification"
            )

        return self