from pathlib import Path
from typing import Any

import yaml
import semver


class PromptRegistryError(Exception):
    """Raised when prompt registry operations fail."""


class PromptRegistry:

    def __init__(self, registry_dir: str = "registry/prompts"):
        self.registry_dir = Path(registry_dir)

        if not self.registry_dir.exists():
            raise PromptRegistryError(
                f"Prompt directory does not exist: {self.registry_dir}"
            )

    def load_prompt_file(self, file_path: Path) -> dict[str, Any]:
        """Load and validate one YAML prompt definition."""

        try:
            with file_path.open("r", encoding="utf-8") as file:
                data = yaml.safe_load(file)

        except yaml.YAMLError as exc:
            raise PromptRegistryError(
                f"Invalid YAML in {file_path}: {exc}"
            ) from exc

        if not isinstance(data, dict):
            raise PromptRegistryError(
                f"Prompt file must contain a YAML mapping: {file_path}"
            )

        self._validate_metadata(data)

        return data

    def _validate_metadata(self, prompt: dict[str, Any]) -> None:
        """Validate mandatory prompt metadata."""

        required_fields = [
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
        ]

        missing_fields = [
            field for field in required_fields
            if field not in prompt
        ]

        if missing_fields:
            raise PromptRegistryError(
                f"Missing required metadata: {missing_fields}"
            )

        try:
            semver.Version.parse(str(prompt["version"]))
        except ValueError as exc:
            raise PromptRegistryError(
                f"Invalid semantic version: {prompt['version']}"
            ) from exc

        if not isinstance(prompt["model_variants"], list):
            raise PromptRegistryError(
                "model_variants must be a list"
            )

        if not isinstance(prompt["default_params"], dict):
            raise PromptRegistryError(
                "default_params must be a mapping"
            )

        if not isinstance(prompt["changelog"], list):
            raise PromptRegistryError(
                "changelog must be a list"
            )

    def get_prompt(
        self,
        prompt_id: str,
        version: str | None = None
    ) -> dict[str, Any]:
        """Retrieve a prompt by ID and optional version."""

        matching_prompts = []

        for file_path in self.registry_dir.glob("*.yaml"):
            prompt = self.load_prompt_file(file_path)

            if prompt["id"] == prompt_id:
                matching_prompts.append(prompt)

        if not matching_prompts:
            raise PromptRegistryError(
                f"Prompt not found: {prompt_id}"
            )

        if version is not None:
            for prompt in matching_prompts:
                if prompt["version"] == version:
                    return prompt

            raise PromptRegistryError(
                f"Version {version} not found for prompt {prompt_id}"
            )

        matching_prompts.sort(
            key=lambda item: semver.Version.parse(
                item["version"]
            ),
            reverse=True
        )

        return matching_prompts[0]

    def list_prompts(self) -> list[dict[str, str]]:
        """List all registered prompts and their versions."""

        results = []

        for file_path in self.registry_dir.glob("*.yaml"):
            prompt = self.load_prompt_file(file_path)

            results.append({
                "id": prompt["id"],
                "version": prompt["version"],
                "description": prompt["description"],
            })

        return sorted(
            results,
            key=lambda item: (item["id"], item["version"])
        )