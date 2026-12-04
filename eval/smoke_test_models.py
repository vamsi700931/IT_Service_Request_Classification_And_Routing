
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from models.ollama_client import (
    OllamaModelClient,
    OllamaClientError,
)

from models.groq_client import (
    GroqModelClient,
    GroqModelClientError,
)


MODELS = [
    {
        "name": "qwen3:8b",
        "provider": "ollama",
    },
    {
        "name": "deepseek-r1:8b",
        "provider": "ollama",
    },
    {
        "name": "openai/gpt-oss-20b",
        "provider": "groq",
    },
]


PROMPT_TEMPLATE = """
Return one JSON object with exactly these fields:

{
    "status": "working",
    "model": "MODEL_NAME"
}

Replace MODEL_NAME with the exact model name provided below.

Model name: MODEL_NAME

Do not include markdown or additional text.
"""


def create_client(model):
    if model["provider"] == "ollama":
        return OllamaModelClient(model["name"])

    if model["provider"] == "groq":
        return GroqModelClient(model["name"])

    raise ValueError(f"Unsupported provider: {model['provider']}")


def main():
    results = []

    for model in MODELS:
        model_name = model["name"]

        print("\n" + "=" * 55)
        print(f"Testing {model_name}")
        print(f"Provider: {model['provider']}")
        print("=" * 55)

        prompt = PROMPT_TEMPLATE.replace(
            "MODEL_NAME", model_name
        )

        try:
            client = create_client(model)
            result = client.generate_json(prompt)

            parsed = json.loads(result["raw_response"])

            json_valid = isinstance(parsed, dict)

            expected_output = {
                "status": "working",
                "model": model_name,
            }

            output_correct = parsed == expected_output

            print("JSON valid:", json_valid)
            print("Expected output matched:", output_correct)
            print("Response:", parsed)
            print("Latency (ms):", result["latency_ms"])
            print("Prompt tokens:", result["prompt_tokens"])
            print("Completion tokens:", result["completion_tokens"])

            results.append({
                "model": model_name,
                "provider": model["provider"],
                "success": output_correct,
                "latency_ms": result["latency_ms"],
                "prompt_tokens": result["prompt_tokens"],
                "completion_tokens": result["completion_tokens"],
            })

        except (
            OllamaClientError,
            GroqModelClientError,
            json.JSONDecodeError,
        ) as exc:
            print("FAILED:", exc)

            results.append({
                "model": model_name,
                "provider": model["provider"],
                "success": False,
            })

        except Exception as exc:
            print("UNEXPECTED ERROR:", exc)

            results.append({
                "model": model_name,
                "provider": model["provider"],
                "success": False,
            })

    print("\n\nFINAL SUMMARY")
    print("=" * 55)

    for result in results:
        status = "PASSED" if result["success"] else "FAILED"
        print(f"{result['model']}: {status}")

    passed = sum(1 for result in results if result["success"])

    print(f"\nModels passed: {passed}/{len(MODELS)}")


if __name__ == "__main__":
    main()
