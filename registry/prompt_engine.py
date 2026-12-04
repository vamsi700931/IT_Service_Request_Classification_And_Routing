
import importlib
import json
from pathlib import Path
from typing import Any

from jinja2 import Environment, StrictUndefined
from pydantic import BaseModel, ValidationError

from registry.prompt_registry import PromptRegistry, PromptRegistryError


class PromptEngineError(Exception):
    """Raised when prompt rendering or schema validation fails."""


class PromptEngine:
    """
    Runtime interface for retrieving prompts, validating inputs,
    rendering templates and validating model outputs.
    """

    def __init__(self, registry: PromptRegistry | None = None):
        self.registry = registry or PromptRegistry()

        self.jinja_environment = Environment(
            undefined=StrictUndefined,
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True,
        )

    @staticmethod
    def load_schema(schema_path: str) -> type[BaseModel]:
        """
        Dynamically load a Pydantic model from a dotted path.

        Example:
        schemas.extractor.ExtractorInput
        """

        try:
            module_path, class_name = schema_path.rsplit(".", 1)
            module = importlib.import_module(module_path)
            schema_class = getattr(module, class_name)

        except (ValueError, ImportError, AttributeError) as exc:
            raise PromptEngineError(
                f"Unable to load schema: {schema_path}"
            ) from exc

        if not isinstance(schema_class, type) or not issubclass(
            schema_class, BaseModel
        ):
            raise PromptEngineError(
                f"Schema must be a Pydantic model: {schema_path}"
            )

        return schema_class

    def validate_input(
        self,
        prompt_definition: dict[str, Any],
        input_data: dict[str, Any],
    ) -> BaseModel:
        """Validate input data using the prompt's declared input schema."""

        schema_class = self.load_schema(
            prompt_definition["input_schema"]
        )

        try:
            return schema_class.model_validate(input_data)

        except ValidationError as exc:
            raise PromptEngineError(
                f"Input validation failed for "
                f"{prompt_definition['id']}: {exc}"
            ) from exc

    def render_prompt(
        self,
        prompt_definition: dict[str, Any],
        validated_input: BaseModel,
    ) -> str:
        """Render the Jinja2 prompt using validated input fields."""

        try:
            template = self.jinja_environment.from_string(
                prompt_definition["template"]
            )

            template_data = validated_input.model_dump(mode="json")

            return template.render(**template_data).strip()

        except Exception as exc:
            raise PromptEngineError(
                f"Prompt rendering failed for "
                f"{prompt_definition['id']}: {exc}"
            ) from exc

    def prepare_request(
        self,
        prompt_id: str,
        input_data: dict[str, Any],
        version: str | None = None,
    ) -> dict[str, Any]:
        """
        Retrieve a prompt, validate its input and render the template.

        Returns the prompt metadata, validated input and rendered prompt.
        """

        try:
            prompt_definition = self.registry.get_prompt(
                prompt_id,
                version,
            )

        except PromptRegistryError:
            raise

        validated_input = self.validate_input(
            prompt_definition,
            input_data,
        )

        rendered_prompt = self.render_prompt(
            prompt_definition,
            validated_input,
        )

        return {
            "prompt_id": prompt_definition["id"],
            "version": prompt_definition["version"],
            "task_type": prompt_definition["task_type"],
            "model_variants": prompt_definition["model_variants"],
            "default_params": prompt_definition["default_params"],
            "validated_input": validated_input,
            "rendered_prompt": rendered_prompt,
        }

    def validate_output(
        self,
        prompt_id: str,
        output_data: str | dict[str, Any],
        version: str | None = None,
    ) -> BaseModel:
        """
        Validate a model response using the prompt's declared
        Pydantic output schema.

        Accepts either a JSON string or a Python dictionary.
        """

        prompt_definition = self.registry.get_prompt(
            prompt_id,
            version,
        )

        schema_class = self.load_schema(
            prompt_definition["output_schema"]
        )

        if isinstance(output_data, str):
            try:
                output_data = json.loads(output_data)

            except json.JSONDecodeError as exc:
                raise PromptEngineError(
                    f"Model output is not valid JSON: {exc}"
                ) from exc

        if not isinstance(output_data, dict):
            raise PromptEngineError(
                "Model output must be a JSON object or dictionary."
            )

        try:
            return schema_class.model_validate(output_data)

        except ValidationError as exc:
            raise PromptEngineError(
                f"Output validation failed for "
                f"{prompt_id}: {exc}"
            ) from exc
