
import pytest
from pydantic import ValidationError

from schemas.classifier import ClassifierOutput
from schemas.common import IssueCategory, RequestScope


def test_valid_in_scope_classification():
    result = ClassifierOutput(
        request_id="REQ-1001",
        category=IssueCategory.NETWORK,
        scope=RequestScope.IN_SCOPE,
        confidence=0.96,
        rationale="The employee reports repeated corporate Wi-Fi disconnections.",
        clarification_question=None,
    )

    assert result.category == IssueCategory.NETWORK
    assert result.scope == RequestScope.IN_SCOPE


def test_valid_out_of_scope_classification():
    result = ClassifierOutput(
        request_id="REQ-1002",
        category=IssueCategory.OTHER,
        scope=RequestScope.OUT_OF_SCOPE,
        confidence=0.98,
        rationale="The employee is asking about a non-IT administrative matter.",
        clarification_question=None,
    )

    assert result.category == IssueCategory.OTHER
    assert result.scope == RequestScope.OUT_OF_SCOPE


def test_valid_ambiguous_classification():
    result = ClassifierOutput(
        request_id="REQ-1003",
        category=IssueCategory.OTHER,
        scope=RequestScope.NEEDS_CLARIFICATION,
        confidence=0.35,
        rationale="The employee says the system is not working but does not identify the affected service.",
        clarification_question="Which application or device is not working?",
    )

    assert result.scope == RequestScope.NEEDS_CLARIFICATION
    assert result.clarification_question is not None


def test_missing_clarification_question_is_rejected():
    with pytest.raises(ValidationError):
        ClassifierOutput(
            request_id="REQ-1004",
            category=IssueCategory.OTHER,
            scope=RequestScope.NEEDS_CLARIFICATION,
            confidence=0.30,
            rationale="The reported problem does not identify the affected IT service.",
            clarification_question=None,
        )


def test_empty_clarification_question_is_rejected():
    with pytest.raises(ValidationError):
        ClassifierOutput(
            request_id="REQ-1005",
            category=IssueCategory.OTHER,
            scope=RequestScope.NEEDS_CLARIFICATION,
            confidence=0.30,
            rationale="The reported problem does not identify the affected IT service.",
            clarification_question="   ",
        )


def test_unnecessary_clarification_question_is_rejected():
    with pytest.raises(ValidationError):
        ClassifierOutput(
            request_id="REQ-1006",
            category=IssueCategory.SOFTWARE,
            scope=RequestScope.IN_SCOPE,
            confidence=0.95,
            rationale="The employee reports a specific application crash.",
            clarification_question="Which application is affected?",
        )


def test_invalid_category_is_rejected():
    with pytest.raises(ValidationError):
        ClassifierOutput(
            request_id="REQ-1007",
            category="DATABASE",
            scope=RequestScope.IN_SCOPE,
            confidence=0.90,
            rationale="The employee reports an IT service problem.",
            clarification_question=None,
        )


def test_confidence_outside_range_is_rejected():
    with pytest.raises(ValidationError):
        ClassifierOutput(
            request_id="REQ-1008",
            category=IssueCategory.NETWORK,
            scope=RequestScope.IN_SCOPE,
            confidence=1.5,
            rationale="The employee reports a network connectivity failure.",
            clarification_question=None,
        )
