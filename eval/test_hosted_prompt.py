
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# Add project root to Python import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from registry.prompt_engine import PromptEngine
from registry.prompt_registry import PromptRegistry
from schemas.extractor import ExtractorOutput


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

GOLDEN_FILE = PROJECT_ROOT / "data" / "golden_cases.jsonl"
RESULT_FILE = (
    PROJECT_ROOT
    / "eval"
    / "results"
    / "hosted_extractor_pilot.jsonl"
)

PROMPT_ID = "IT_REQUEST_EXTRACTOR"
PROMPT_VERSION = "1.1.0"

CASE_IDS = ["REQ-1001", "REQ-1002"]

SILICONFLOW_URL = "https://api.siliconflow.com/v1/chat/completions"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

MODELS = [
    {
        "name": "Qwen",
        "provider": "SiliconFlow",
        "model": "Qwen/Qwen3-30B-A3B-Instruct-2507",
        "api_key_env": "SILICONFLOW_API_KEY",
        "url": SILICONFLOW_URL,
        "temperature": 0.0,
    },
    {
        "name": "DeepSeek",
        "provider": "SiliconFlow",
        "model": "deepseek-ai/DeepSeek-R1",
        "api_key_env": "SILICONFLOW_API_KEY",
        "url": SILICONFLOW_URL,
        "temperature": 0.6,
    },
    {
        "name": "GPT-OSS 20B",
        "provider": "Groq",
        "model": "openai/gpt-oss-20b",
        "api_key_env": "GROQ_API_KEY",
        "url": GROQ_URL,
        "temperature": 0.0,
    },
]

COMPARE_FIELDS = [
    "summary",
    "affected_service",
    "symptoms",
    "affected_users",
    "business_impact",
    "urgency",
    "critical_service_affected",
    "workaround_available",
    "missing_information",
]


# ---------------------------------------------------------
# Load golden cases
# ---------------------------------------------------------

def load_golden_cases():
    cases = {}

    with GOLDEN_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            case = json.loads(line)
            if case["request_id"] in CASE_IDS:
                cases[case["request_id"]] = case

    missing = set(CASE_IDS) - set(cases)

    if missing:
        raise RuntimeError(
            f"Golden cases not found: {sorted(missing)}"
        )

    return [cases[case_id] for case_id in CASE_IDS]


# ---------------------------------------------------------
# Parse model JSON response
# ---------------------------------------------------------

def parse_json_response(content):
    if not content:
        raise ValueError("Model returned an empty response.")

    content = content.strip()

    # Remove optional Markdown code fences.
    content = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        content,
        flags=re.IGNORECASE,
    ).strip()

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Attempt to extract the outermost JSON object.
        start = content.find("{")
        end = content.rfind("}")

        if start == -1 or end <= start:
            raise ValueError(
                "No valid JSON object found in model response."
            )

        return json.loads(content[start:end + 1])


# ---------------------------------------------------------
# Call hosted model
# ---------------------------------------------------------


def call_model(model_config, prompt):
    api_key = os.getenv(model_config["api_key_env"])

    if not api_key:
        raise RuntimeError(
            f"Environment variable "
            f"{model_config['api_key_env']} is not set."
        )

    start = time.perf_counter()

    if model_config["provider"] == "Groq":
        from groq import Groq

        client = Groq(api_key=api_key)

        response = client.chat.completions.create(
            model=model_config["model"],
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0,
            max_completion_tokens=2500,
            reasoning_effort="low",
            reasoning_format="hidden",
        )

        latency_ms = round(
            (time.perf_counter() - start) * 1000, 2
        )

        return {
            "raw_response": (
                response.choices[0].message.content or ""
            ),
            "latency_ms": latency_ms,
            "usage": (
                response.usage.model_dump()
                if response.usage else {}
            ),
            "finish_reason": response.choices[0].finish_reason,
        }

    # SiliconFlow requests are intentionally not retried here.
    raise RuntimeError(
        "SiliconFlow is currently unavailable due to "
        "insufficient account balance."
    )



# ---------------------------------------------------------
# Validate output and compare with ground truth
# ---------------------------------------------------------

def validate_and_compare(raw_response, expected):
    result = {
        "first_pass_schema_valid": False,
        "validation_error": None,
        "parsed_output": None,
        "field_accuracy": None,
        "correct_fields": 0,
        "compared_fields": 0,
    }

    try:
        parsed = parse_json_response(raw_response)

        validated = ExtractorOutput.model_validate(parsed)
        actual = validated.model_dump(mode="json")

        result["first_pass_schema_valid"] = True
        result["parsed_output"] = actual

        compared = 0
        correct = 0
        field_results = {}

        for field in COMPARE_FIELDS:
            if field not in expected:
                continue

            expected_value = expected[field]
            actual_value = actual.get(field)

            compared += 1
            is_correct = actual_value == expected_value

            if is_correct:
                correct += 1

            field_results[field] = {
                "expected": expected_value,
                "actual": actual_value,
                "correct": is_correct,
            }

        result["correct_fields"] = correct
        result["compared_fields"] = compared
        result["field_accuracy"] = (
            round(correct / compared, 4)
            if compared else None
        )
        result["field_results"] = field_results

    except Exception as exc:
        result["validation_error"] = str(exc)

    return result


# ---------------------------------------------------------
# Run one model against the selected golden cases
# ---------------------------------------------------------

def evaluate_model(model_config, cases, prompt_engine):
    print("\n" + "=" * 75)
    print(
        f"MODEL: {model_config['name']} | "
        f"{model_config['model']}"
    )
    print("=" * 75)

    records = []

    for case in cases:
        request_id = case["request_id"]
        print(f"\nCase: {request_id}")

        input_data = {
            "request_id": request_id,
            "request_text": case["request_text"],
        }

        prepared = prompt_engine.prepare_request(
            PROMPT_ID,
            input_data,
            version=PROMPT_VERSION,
        )

        prompt = prepared["rendered_prompt"]

        record = {
            "request_id": request_id,
            "prompt_id": PROMPT_ID,
            "prompt_version": PROMPT_VERSION,
            "provider": model_config["provider"],
            "model": model_config["model"],
        }

        try:
            response = call_model(model_config, prompt)

            expected = case["expected"]

            evaluation = validate_and_compare(
                response["raw_response"],
                expected,
            )

            record.update({
                "status": "COMPLETED",
                "latency_ms": response["latency_ms"],
                "usage": response["usage"],
                "finish_reason": response["finish_reason"],
                "raw_response": response["raw_response"],
                **evaluation,
            })

            print(
                f"Latency: {response['latency_ms']} ms"
            )
            print(
                "First-pass schema validity: "
                f"{evaluation['first_pass_schema_valid']}"
            )
            print(
                "Field accuracy: "
                f"{evaluation['field_accuracy']}"
            )

            if evaluation["validation_error"]:
                print(
                    "Validation error: "
                    f"{evaluation['validation_error']}"
                )

        except Exception as exc:
            record.update({
                "status": "FAILED",
                "error": str(exc),
            })

            print(f"[FAILED] {exc}")

        records.append(record)

    return records


# ---------------------------------------------------------
# Main
# ---------------------------------------------------------

def main():
    print("=" * 75)
    print("HOSTED EXTRACTOR PROMPT EVALUATION")
    print(f"Prompt: {PROMPT_ID} v{PROMPT_VERSION}")
    print(f"Cases: {', '.join(CASE_IDS)}")
    print("=" * 75)

    cases = load_golden_cases()

    registry = PromptRegistry(
        registry_dir=str(PROJECT_ROOT / "registry" / "prompts")
    )
    prompt_engine = PromptEngine(registry=registry)

    all_records = []

    for model_config in MODELS:
        records = evaluate_model(
            model_config,
            cases,
            prompt_engine,
        )
        all_records.extend(records)

    RESULT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with RESULT_FILE.open(
        "w",
        encoding="utf-8",
    ) as file:
        for record in all_records:
            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    print("\n" + "=" * 75)
    print("EVALUATION SUMMARY")
    print("=" * 75)

    for model_config in MODELS:
        model_records = [
            record for record in all_records
            if record["model"] == model_config["model"]
        ]

        completed = [
            record for record in model_records
            if record["status"] == "COMPLETED"
        ]

        valid = [
            record for record in completed
            if record["first_pass_schema_valid"]
        ]

        print(f"\n{model_config['name']}")
        print(f"Completed cases: {len(completed)}/{len(CASE_IDS)}")
        print(f"First-pass schema-valid cases: {len(valid)}")

        accuracies = [
            record["field_accuracy"]
            for record in completed
            if record.get("field_accuracy") is not None
        ]

        if accuracies:
            print(
                "Mean field accuracy: "
                f"{sum(accuracies) / len(accuracies):.2%}"
            )

        latencies = [
            record["latency_ms"]
            for record in completed
            if "latency_ms" in record
        ]

        if latencies:
            print(
                "Mean latency: "
                f"{sum(latencies) / len(latencies):.2f} ms"
            )

    print("\nDetailed results saved to:")
    print(RESULT_FILE)


if __name__ == "__main__":
    main()
