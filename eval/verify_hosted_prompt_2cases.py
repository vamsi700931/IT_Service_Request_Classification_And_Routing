
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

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
    PROJECT_ROOT / "eval" / "results"
    / "hosted_prompt_verification_2cases.jsonl"
)

PROMPT_ID = "IT_REQUEST_EXTRACTOR"
PROMPT_VERSION = "1.1.0"
CASE_IDS = ["REQ-1001", "REQ-1002"]

SILICONFLOW_URL = "https://api.siliconflow.com/v1/chat/completions"

MODELS = [
    {
        "name": "Qwen",
        "provider": "SiliconFlow",
        "model": "Qwen/Qwen3-30B-A3B-Instruct-2507",
        "api_key_env": "SILICONFLOW_API_KEY",
        "temperature": 0.0,
    },
    {
        "name": "DeepSeek",
        "provider": "SiliconFlow",
        "model": "deepseek-ai/DeepSeek-R1",
        "api_key_env": "SILICONFLOW_API_KEY",
        "temperature": 0.6,
    },
    {
        "name": "GPT-OSS 20B",
        "provider": "Groq",
        "model": "openai/gpt-oss-20b",
        "api_key_env": "GROQ_API_KEY",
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
# Load cases
# ---------------------------------------------------------

def load_cases():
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
        raise RuntimeError(f"Missing golden cases: {sorted(missing)}")

    return [cases[case_id] for case_id in CASE_IDS]


# ---------------------------------------------------------
# Parse JSON response
# ---------------------------------------------------------

def parse_json_response(content):
    if not content:
        raise ValueError("Empty model response.")

    content = content.strip()

    content = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        content,
        flags=re.IGNORECASE,
    ).strip()

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        start = content.find("{")
        end = content.rfind("}")

        if start < 0 or end <= start:
            raise ValueError("No JSON object found in model response.")

        return json.loads(content[start:end + 1])


# ---------------------------------------------------------
# SiliconFlow inference
# ---------------------------------------------------------

def call_siliconflow(config, prompt):
    api_key = os.getenv(config["api_key_env"])

    if not api_key:
        raise RuntimeError(
            f"{config['api_key_env']} environment variable is not set."
        )

    payload = {
        "model": config["model"],
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": config["temperature"],
        "max_tokens": 2500,
        "stream": False,
    }

    request = urllib.request.Request(
        SILICONFLOW_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    start = time.perf_counter()

    try:
        with urllib.request.urlopen(request, timeout=240) as response:
            response_data = json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"SiliconFlow HTTP {exc.code}: {error_body}"
        ) from exc

    latency_ms = round((time.perf_counter() - start) * 1000, 2)

    choice = response_data["choices"][0]

    return {
        "raw_response": choice["message"].get("content") or "",
        "latency_ms": latency_ms,
        "usage": response_data.get("usage", {}),
        "finish_reason": choice.get("finish_reason"),
    }


# ---------------------------------------------------------
# Groq inference using official SDK
# ---------------------------------------------------------

def call_groq(config, prompt):
    api_key = os.getenv(config["api_key_env"])

    if not api_key:
        raise RuntimeError(
            f"{config['api_key_env']} environment variable is not set."
        )

    from groq import Groq

    client = Groq(api_key=api_key)

    start = time.perf_counter()

    response = client.chat.completions.create(
        model=config["model"],
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0,
        max_completion_tokens=2500,
        reasoning_effort="low",
        reasoning_format="hidden",
    )

    latency_ms = round((time.perf_counter() - start) * 1000, 2)

    return {
        "raw_response": response.choices[0].message.content or "",
        "latency_ms": latency_ms,
        "usage": (
            response.usage.model_dump()
            if response.usage else {}
        ),
        "finish_reason": response.choices[0].finish_reason,
    }


# ---------------------------------------------------------
# Model dispatcher
# ---------------------------------------------------------

def call_model(config, prompt):
    if config["provider"] == "SiliconFlow":
        return call_siliconflow(config, prompt)

    if config["provider"] == "Groq":
        return call_groq(config, prompt)

    raise ValueError(f"Unsupported provider: {config['provider']}")


# ---------------------------------------------------------
# Validate and compare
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

        correct = 0
        compared = 0
        field_results = {}

        for field in COMPARE_FIELDS:
            expected_value = expected.get(field)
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

        result.update({
            "first_pass_schema_valid": True,
            "parsed_output": actual,
            "correct_fields": correct,
            "compared_fields": compared,
            "field_accuracy": round(correct / compared, 4),
            "field_results": field_results,
        })

    except Exception as exc:
        result["validation_error"] = str(exc)

    return result


# ---------------------------------------------------------
# Evaluate one model
# ---------------------------------------------------------

def evaluate_model(config, cases, engine):
    print("\n" + "=" * 75)
    print(f"MODEL: {config['name']} | {config['model']}")
    print("=" * 75)

    records = []

    for case in cases:
        request_id = case["request_id"]
        print(f"\nTesting {request_id}...")

        input_data = {
            "request_id": request_id,
            "request_text": case["request_text"],
        }

        prepared = engine.prepare_request(
            PROMPT_ID,
            input_data,
            version=PROMPT_VERSION,
        )

        record = {
            "request_id": request_id,
            "prompt_id": PROMPT_ID,
            "prompt_version": PROMPT_VERSION,
            "provider": config["provider"],
            "model": config["model"],
        }

        try:
            response = call_model(config, prepared["rendered_prompt"])

            evaluation = validate_and_compare(
                response["raw_response"],
                case["expected"],
            )

            record.update({
                "status": "COMPLETED",
                "latency_ms": response["latency_ms"],
                "usage": response["usage"],
                "finish_reason": response["finish_reason"],
                "raw_response": response["raw_response"],
                **evaluation,
            })

            print(f"Latency: {response['latency_ms']} ms")
            print(
                "Schema valid: "
                f"{evaluation['first_pass_schema_valid']}"
            )
            print(f"Field accuracy: {evaluation['field_accuracy']}")

            if evaluation["validation_error"]:
                print(f"Validation error: {evaluation['validation_error']}")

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
    print("HOSTED PROMPT VERIFICATION — THREE MODELS, TWO CASES")
    print(f"Prompt: {PROMPT_ID} v{PROMPT_VERSION}")
    print(f"Cases: {', '.join(CASE_IDS)}")
    print("=" * 75)

    cases = load_cases()

    registry = PromptRegistry(
        registry_dir=str(PROJECT_ROOT / "registry" / "prompts")
    )
    engine = PromptEngine(registry=registry)

    all_records = []

    for config in MODELS:
        records = evaluate_model(config, cases, engine)
        all_records.extend(records)

    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with RESULT_FILE.open("w", encoding="utf-8") as file:
        for record in all_records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    print("\n" + "=" * 75)
    print("FINAL SUMMARY")
    print("=" * 75)

    for config in MODELS:
        model_records = [
            record for record in all_records
            if record["model"] == config["model"]
        ]

        completed = [
            record for record in model_records
            if record["status"] == "COMPLETED"
        ]

        valid = [
            record for record in completed
            if record["first_pass_schema_valid"]
        ]

        accuracies = [
            record["field_accuracy"]
            for record in completed
            if record.get("field_accuracy") is not None
        ]

        print(f"\n{config['name']} ({config['provider']})")
        print(f"Completed: {len(completed)}/{len(CASE_IDS)}")
        print(f"Schema valid: {len(valid)}/{len(completed)}")

        if accuracies:
            print(f"Mean field accuracy: {sum(accuracies) / len(accuracies):.2%}")

        for record in model_records:
            if record["status"] == "FAILED":
                print(f"Error for {record['request_id']}: {record['error']}")

    print("\nDetailed results saved to:")
    print(RESULT_FILE)


if __name__ == "__main__":
    main()
