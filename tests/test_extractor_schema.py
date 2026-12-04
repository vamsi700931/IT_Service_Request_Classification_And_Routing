import pytest
from pydantic import ValidationError

from schemas.extractor import ExtractorInput, ExtractorOutput, WorkaroundAvailability


def valid_output(**overrides):
    data = {
        "request_id": "REQ-2001",
        "summary": "Employee cannot access the corporate email service.",
        "affected_service": "Corporate Email",
        "symptoms": ["Login fails"],
        "affected_users": 1,
        "business_impact": "LOW",
        "urgency": "MEDIUM",
        "critical_service_affected": False,
        "workaround_available": "UNKNOWN",
        "missing_information": [],
    }
    data.update(overrides)
    return data


def test_extractor_input_accepts_valid_request():
    item = ExtractorInput(request_id="REQ-2001", request_text="Email login fails for me.")
    assert item.request_id == "REQ-2001"


def test_extractor_input_rejects_invalid_request_id():
    with pytest.raises(ValidationError):
        ExtractorInput(request_id="BAD-1", request_text="Email login fails for me.")


def test_extractor_input_rejects_blank_request_text():
    with pytest.raises(ValidationError):
        ExtractorInput(request_id="REQ-2001", request_text="          ")


def test_extractor_output_accepts_valid_record():
    result = ExtractorOutput.model_validate(valid_output())
    assert result.workaround_available == WorkaroundAvailability.UNKNOWN


def test_extractor_output_rejects_non_integer_affected_users():
    with pytest.raises(ValidationError):
        ExtractorOutput.model_validate(valid_output(affected_users="All staff"))


def test_extractor_output_rejects_out_of_range_affected_users():
    with pytest.raises(ValidationError):
        ExtractorOutput.model_validate(valid_output(affected_users=100001))


def test_extractor_output_rejects_too_many_symptoms():
    with pytest.raises(ValidationError):
        ExtractorOutput.model_validate(valid_output(symptoms=[f"s{i}" for i in range(11)]))


def test_extractor_output_rejects_invalid_workaround_enum():
    with pytest.raises(ValidationError):
        ExtractorOutput.model_validate(valid_output(workaround_available="MAYBE"))
