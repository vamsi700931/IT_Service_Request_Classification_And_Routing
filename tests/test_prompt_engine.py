
import pytest

from registry.prompt_engine import PromptEngine, PromptEngineError


@pytest.fixture
def engine():
    return PromptEngine()


def test_prepare_request_renders_extractor_prompt(engine):
    prepared = engine.prepare_request(
        prompt_id="IT_REQUEST_EXTRACTOR",
        version="1.0.0",
        input_data={
            "request_id": "REQ-2001",
            "request_text": "My laptop screen is flickering."
        },
    )

    assert prepared["prompt_id"] == "IT_REQUEST_EXTRACTOR"
    assert prepared["version"] == "1.0.0"
    assert "REQ-2001" in prepared["rendered_prompt"]
    assert "My laptop screen is flickering." in prepared["rendered_prompt"]


def test_prepare_request_rejects_invalid_input(engine):
    with pytest.raises(PromptEngineError):
        engine.prepare_request(
            prompt_id="IT_REQUEST_EXTRACTOR",
            input_data={
                "request_id": "INVALID",
                "request_text": "Short"
            },
        )


def test_prepare_request_uses_latest_version(engine):
    prepared = engine.prepare_request(
        prompt_id="IT_REQUEST_EXTRACTOR",
        input_data={
            "request_id": "REQ-2002",
            "request_text": "My company laptop will not start."
        },
    )

    assert prepared["version"] == "1.3.0"


def test_validate_output_accepts_valid_extractor_response(engine):
    output = {
        "request_id": "REQ-2001",
        "summary": "Employee laptop screen flickers intermittently.",
        "affected_service": "Laptop display",
        "symptoms": ["Screen flickering"],
        "affected_users": 1,
        "business_impact": "LOW",
        "urgency": "MEDIUM",
        "critical_service_affected": False,
        "workaround_available": "YES",
        "missing_information": [],
    }

    validated = engine.validate_output(
        prompt_id="IT_REQUEST_EXTRACTOR",
        output_data=output,
        version="1.0.0",
    )

    assert validated.request_id == "REQ-2001"


def test_validate_output_rejects_invalid_response(engine):
    output = {
        "request_id": "REQ-2001",
        "summary": "Employee cannot access the application.",
        "business_impact": "EXTREME",
        "workaround_available": "MAYBE",
    }

    with pytest.raises(PromptEngineError):
        engine.validate_output(
            prompt_id="IT_REQUEST_EXTRACTOR",
            output_data=output,
        )


def test_validate_output_accepts_json_string(engine):
    output = """
    {
        "request_id": "REQ-2001",
        "summary": "Employee laptop screen flickers intermittently.",
        "affected_service": "Laptop display",
        "symptoms": ["Screen flickering"],
        "affected_users": 1,
        "business_impact": "LOW",
        "urgency": "MEDIUM",
        "critical_service_affected": false,
        "workaround_available": "YES",
        "missing_information": []
    }
    """

    validated = engine.validate_output(
        prompt_id="IT_REQUEST_EXTRACTOR",
        output_data=output,
    )

    assert validated.request_id == "REQ-2001"
