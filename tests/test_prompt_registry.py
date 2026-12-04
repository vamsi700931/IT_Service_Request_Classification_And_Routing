
import pytest

from registry.prompt_registry import PromptRegistry, PromptRegistryError
from pathlib import Path
import yaml


@pytest.fixture
def registry():
    return PromptRegistry("registry/prompts")


def test_registry_discovers_four_prompts(registry):
    prompts = registry.list_prompts()

    # Four distinct prompt IDs, with nine versioned YAML records.
    prompt_ids = {prompt["id"] for prompt in prompts}

    assert len(prompt_ids) == 4
    assert len(prompts) == 9


def test_retrieve_latest_prompt_version(registry):
    prompt = registry.get_prompt("IT_REQUEST_EXTRACTOR")

    assert prompt["id"] == "IT_REQUEST_EXTRACTOR"
    assert prompt["version"] == "1.3.0"


def test_retrieve_specific_prompt_version(registry):
    prompt = registry.get_prompt("IT_REQUEST_EXTRACTOR", "1.0.0")

    assert prompt["id"] == "IT_REQUEST_EXTRACTOR"
    assert prompt["version"] == "1.0.0"


def test_unknown_prompt_raises_error(registry):
    with pytest.raises(PromptRegistryError):
        registry.get_prompt("UNKNOWN_PROMPT")


def test_unknown_version_raises_error(registry):
    with pytest.raises(PromptRegistryError):
        registry.get_prompt("IT_REQUEST_EXTRACTOR", "9.9.9")


def test_all_prompt_files_have_required_metadata(registry):
    required_fields = {
        "id",
        "version",
        "owner",
        "description",
        "task_type",
        "input_schema",
        "output_schema",
        "template",
        "model_variants",
        "default_params",
        "changelog",
        "created_at",
    }

    prompt_files = list(Path("registry/prompts").glob("*.yaml"))

    assert len(prompt_files) == 9

    for prompt_file in prompt_files:
        with prompt_file.open("r", encoding="utf-8") as file:
            prompt = yaml.safe_load(file)

        assert isinstance(prompt, dict), (
            f"{prompt_file.name} must contain a YAML mapping"
        )

        missing_fields = required_fields - prompt.keys()

        assert not missing_fields, (
            f"{prompt_file.name} is missing metadata fields: "
            f"{sorted(missing_fields)}"
        )