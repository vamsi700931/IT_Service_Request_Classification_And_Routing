
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from groq import Groq
from registry.prompt_engine import PromptEngine
from registry.prompt_registry import PromptRegistry
from schemas.extractor import ExtractorOutput


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

GOLDEN_FILE = PROJECT_ROOT / "data" / "golden_cases.jsonl"
RESULT_FILE = (
    PROJECT_ROOT / "eval" / "results"
    / "extractor_version_comparison_v1_1_v1_2_v1_3.jsonl"
)

PROMPT_ID = "IT_REQUEST_EXTRACTOR"
VERSIONS = ["1.1.0", "1.2.0", "1.3.0"]
CASE_IDS = ["REQ-1001", "REQ-1002"]

MODEL = "openai/gpt-oss-20b"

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
            raise ValueError("No JSON object found.")

        return json.loads(content[start:end + 1])


# ---------------------------------------------------------
# Normalize values for secondary comparison
# ---------------------------------------------------------

def normalize_text(value):
    if value is None:
        return None

    if isinstance(value, str):
        value = unicodedata.normalize("NFKC", value)
        value = value.casefold()
        value = re.sub(r"\s+", " ", value).strip()
        return value

    if isinstance(value, list):
        return [normalize_text(item) for item in value]

    return value


def compare_values(actual, expected):
    exact_match = actual == expected

    normalized_match = (
        normalize_text(actual) == normalize_text(expected)
    )

    return exact_match, normalized_match


# ---------------------------------------------------------
# Call GPT-OSS through Groq SDK
# ---------------------------------------------------------

def call_groq(client, prompt):
    start = time.perf_counter()

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0,
        max_completion_tokens=2500,
        reasoning_effort="low",
        reasoning_format="hidden",
    )

    latency_ms = round(
        (time.perf_counter() - start) * 1000,
        2,
    )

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
# Validate and compare output
# ---------------------------------------------------------

def validate_and_compare(raw_response, expected):
    result = {
        "schema_valid": False,
        "validation_error": None,
        "parsed_output": None,
        "exact_accuracy": None,
        "normalized_accuracy": None,
        "exact_correct_fields": 0,
        "normalized_correct_fields": 0,
        "compared_fields": len(COMPARE_FIELDS),
        "field_results": {},
    }

    try:
        parsed = parse_json_response(raw_response)
        validated = ExtractorOutput.model_validate(parsed)
        actual = validated.model_dump(mode="json")

        exact_correct = 0
        normalized_correct = 0
        field_results = {}

        for field in COMPARE_FIELDS:
            expected_value = expected.get(field)
            actual_value = actual.get(field)

            exact_match, normalized_match = compare_values(
                actual_value,
                expected_value,
            )

            exact_correct += int(exact_match)
            normalized_correct += int(normalized_match)

            field_results[field] = {
                "expected": expected_value,
                "actual": actual_value,
                "exact_match": exact_match,
                "normalized_match": normalized_match,
            }

        total = len(COMPARE_FIELDS)

        result.update({
            "schema_valid": True,
            "parsed_output": actual,
            "exact_correct_fields": exact_correct,
            "normalized_correct_fields": normalized_correct,
            "exact_accuracy": round(exact_correct / total, 4),
            "normalized_accuracy": round(
                normalized_correct / total, 4
            ),
            "field_results": field_results,
        })

    except Exception as exc:
        result["validation_error"] = str(exc)

    return result


# ---------------------------------------------------------
# Run one prompt version against one case
# ---------------------------------------------------------

def evaluate_case(
    client,
    engine,
    version,
    case,
):
    request_id = case["request_id"]

    prepared = engine.prepare_request(
        PROMPT_ID,
        {
            "request_id": request_id,
            "request_text": case["request_text"],
        },
        version=version,
    )

    print(f"\nVersion {version} | {request_id}")

    response = call_groq(
        client,
        prepared["rendered_prompt"],
    )

    evaluation = validate_and_compare(
        response["raw_response"],
        case["expected"],
    )

    record = {
        "request_id": request_id,
        "prompt_id": PROMPT_ID,
        "prompt_version": version,
        "provider": "Groq",
        "model": MODEL,
        "status": "COMPLETED",
        "latency_ms": response["latency_ms"],
        "usage": response["usage"],
        "finish_reason": response["finish_reason"],
        "raw_response": response["raw_response"],
        **evaluation,
    }

    print(f"Latency: {record['latency_ms']} ms")
    print(f"Schema valid: {record['schema_valid']}")
    print(f"Exact accuracy: {record['exact_accuracy']}")
    print(f"Normalized accuracy: {record['normalized_accuracy']}")

    if record["validation_error"]:
        print(f"Validation error: {record['validation_error']}")

    return record


# ---------------------------------------------------------
# Summary
# ---------------------------------------------------------

def print_summary(records):
    print("\n" + "=" * 75)
    print("PROMPT VERSION COMPARISON")
    print("=" * 75)

    for version in VERSIONS:
        version_records = [
            r for r in records
            if r["prompt_version"] == version
        ]

        completed = [
            r for r in version_records
            if r["status"] == "COMPLETED"
        ]

        valid = [
            r for r in completed
            if r["schema_valid"]
        ]

        exact_scores = [
            r["exact_accuracy"]
            for r in completed
            if r["exact_accuracy"] is not None
        ]

        normalized_scores = [
            r["normalized_accuracy"]
            for r in completed
            if r["normalized_accuracy"] is not None
        ]

        latencies = [
            r["latency_ms"]
            for r in completed
        ]

        print(f"\nPrompt version: {version}")
        print(f"Completed: {len(completed)}/{len(CASE_IDS)}")
        print(f"Schema valid: {len(valid)}/{len(completed)}")

        if exact_scores:
            print(
                "Mean exact accuracy: "
                f"{sum(exact_scores) / len(exact_scores):.2%}"
            )

        if normalized_scores:
            print(
                "Mean normalized accuracy: "
                f"{sum(normalized_scores) / len(normalized_scores):.2%}"
            )

        if latencies:
            print(
                "Mean latency: "
                f"{sum(latencies) / len(latencies):.2f} ms"
            )


# ---------------------------------------------------------
# Main
# ---------------------------------------------------------

def main():
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY environment variable is not set."
        )

    print("=" * 75)
    print("EXTRACTOR PROMPT VERSION COMPARISON")
    print(f"Model: {MODEL}")
    print(f"Prompt: {PROMPT_ID}")
    print(f"Versions: {', '.join(VERSIONS)}")
    print(f"Cases: {', '.join(CASE_IDS)}")
    print("=" * 75)

    cases = load_cases()

    registry = PromptRegistry(
        registry_dir=str(PROJECT_ROOT / "registry" / "prompts")
    )

    engine = PromptEngine(registry=registry)
    client = Groq(api_key=api_key)

    all_records = []

    # Run versions sequentially, using identical cases.
    for version in VERSIONS:
        for case in cases:
            try:
                record = evaluate_case(
                    client,
                    engine,
                    version,
                    case,
                )
            except Exception as exc:
                record = {
                    "request_id": case["request_id"],
                    "prompt_id": PROMPT_ID,
                    "prompt_version": version,
                    "provider": "Groq",
                    "model": MODEL,
                    "status": "FAILED",
                    "error": str(exc),
                }

                print(f"[FAILED] {version} {case['request_id']}: {exc}")

            all_records.append(record)

    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with RESULT_FILE.open("w", encoding="utf-8") as file:
        for record in all_records:
            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    print_summary(all_records)

    print("\nDetailed results saved to:")
    print(RESULT_FILE)


if __name__ == "__main__":
    main()
