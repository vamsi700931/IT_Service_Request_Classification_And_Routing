
import argparse
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from registry.prompt_engine import PromptEngine
from registry.prompt_registry import PromptRegistry
from models.ollama_client import OllamaModelClient
from models.groq_client import GroqModelClient


ROOT = Path(__file__).resolve().parents[1]
GOLDEN_FILE = ROOT / "data" / "golden_cases.jsonl"
RESULTS_DIR = ROOT / "eval" / "results"

PROMPT_TASKS = {
    "IT_REQUEST_EXTRACTOR": "extractor",
    "IT_CATEGORY_CLASSIFIER": "classifier",
    "IT_PRIORITY_CLASSIFIER": "priority",
    "IT_TEAM_RECOMMENDER": "recommender",
}

# Fields compared against the ground-truth expected output.
ACCURACY_FIELDS = {
    "extractor": [
        "summary",
        "affected_service",
        "symptoms",
        "affected_users",
        "business_impact",
        "urgency",
        "critical_service_affected",
        "workaround_available",
        "missing_information",
    ],
    "classifier": [
        "category",
        "scope",
    ],
    "priority": [
        "priority",
        "escalation_required",
    ],
    "recommender": [
        "assigned_team",
        "escalation_recipient",
    ],
}


def load_cases() -> list[dict[str, Any]]:
    with GOLDEN_FILE.open(encoding="utf-8") as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def load_prompt_versions(
    registry: PromptRegistry,
    prompt_filter: str | None,
    version_filter: str | None,
) -> list[dict[str, Any]]:
    selected = []

    for item in registry.list_prompts():
        prompt_id = item["id"]
        version = item["version"]

        if prompt_filter and prompt_id != prompt_filter:
            continue

        if version_filter and version != version_filter:
            continue

        selected.append(
            registry.get_prompt(prompt_id, version)
        )

    return selected


def make_input(
    task: str,
    case: dict[str, Any],
) -> dict[str, Any] | None:
    expected = case["expected"]
    request_id = case["request_id"]

    if task == "extractor":
        return {
            "request_id": request_id,
            "request_text": case["request_text"],
        }

    if task == "classifier":
        return {
            "request_id": request_id,
            "summary": expected["summary"],
            "affected_service": expected.get("affected_service"),
            "symptoms": expected.get("symptoms", []),
            "business_impact": expected.get("business_impact"),
        }

    if task == "priority":
        if expected.get("priority") is None:
            return None

        return {
            "request_id": request_id,
            "business_impact": expected.get("business_impact"),
            "urgency": expected.get("urgency"),
            "affected_users": expected.get("affected_users"),
            "critical_service_affected": expected.get(
                "critical_service_affected"
            ),
            "workaround_available": expected.get(
                "workaround_available", "UNKNOWN"
            ),
        }

    if task == "recommender":
        if (
            expected.get("priority") is None
            or expected.get("assigned_team") is None
        ):
            return None

        return {
            "request_id": request_id,
            "category": expected["category"],
            "priority": expected["priority"],
            "summary": expected["summary"],
            "escalation_required": expected["escalation_required"],
        }

    raise ValueError(f"Unknown task: {task}")


def make_client(provider: str, model: str):
    if provider == "ollama":
        return OllamaModelClient(model)

    if provider == "groq":
        return GroqModelClient(model)

    raise ValueError(f"Unsupported provider: {provider}")


def json_value(value: Any) -> Any:
    """Convert Pydantic models and enums into JSON-compatible values."""
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")

    return value


def expected_output(
    task: str,
    expected: dict[str, Any],
) -> dict[str, Any]:
    if task == "extractor":
        return {
            field: expected.get(field)
            for field in ACCURACY_FIELDS[task]
        }

    if task == "classifier":
        return {
            "category": expected.get("category"),
            "scope": expected.get("scope"),
        }

    if task == "priority":
        return {
            "priority": expected.get("priority"),
            "escalation_required": expected.get(
                "escalation_required"
            ),
        }

    if task == "recommender":
        return {
            "assigned_team": expected.get("assigned_team"),
            "escalation_recipient": expected.get(
                "escalation_recipient"
            ),
        }

    raise ValueError(f"Unknown task: {task}")


def compare_output(
    task: str,
    actual: dict[str, Any],
    expected: dict[str, Any],
) -> dict[str, Any]:
    comparisons = {}

    for field in ACCURACY_FIELDS[task]:
        comparisons[field] = (
            actual.get(field) == expected.get(field)
        )

    total = len(comparisons)
    correct = sum(comparisons.values())

    return {
        "field_results": comparisons,
        "correct_fields": correct,
        "total_fields": total,
        "field_accuracy": correct / total if total else None,
        "exact_match": all(comparisons.values()),
    }


def percentile(values: list[float], fraction: float):
    if not values:
        return None

    ordered = sorted(values)

    if len(ordered) == 1:
        return round(ordered[0], 2)

    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower

    result = (
        ordered[lower] * (1 - weight)
        + ordered[upper] * weight
    )

    return round(result, 2)


def run_model_call(
    client,
    prompt: str,
    params: dict[str, Any],
) -> dict[str, Any]:
    return client.generate_json(
        prompt,
        temperature=params.get("temperature", 0.0),
        top_p=params.get("top_p", 0.9),
        num_predict=params.get("num_predict", 500),
    )


def evaluate_one(
    engine: PromptEngine,
    registry: PromptRegistry,
    client,
    prompt_definition: dict[str, Any],
    task: str,
    case: dict[str, Any],
    provider: str,
    model: str,
) -> dict[str, Any]:
    prompt_id = prompt_definition["id"]
    version = prompt_definition["version"]
    request_id = case["request_id"]

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "request_id": request_id,
        "prompt_id": prompt_id,
        "prompt_version": version,
        "task": task,
        "provider": provider,
        "model": model,
        "skipped": False,
        "first_pass_schema_valid": False,
        "after_repair_schema_valid": False,
        "repair_attempted": False,
        "latency_ms": None,
        "prompt_tokens": None,
        "completion_tokens": None,
        "first_pass_error": None,
        "repair_error": None,
        "first_pass_output": None,
        "final_output": None,
        "field_results": None,
        "field_accuracy": None,
        "exact_match": None,
    }

    input_data = make_input(task, case)

    if input_data is None:
        record["skipped"] = True
        record["skip_reason"] = (
            "Ground-truth output is not applicable "
            "because required downstream information is unavailable."
        )
        return record

    try:
        prepared = engine.prepare_request(
            prompt_id,
            input_data,
            version,
        )

        params = prepared["default_params"]
        rendered_prompt = prepared["rendered_prompt"]

        start = time.perf_counter()
        response = run_model_call(
            client,
            rendered_prompt,
            params,
        )
        elapsed = (time.perf_counter() - start) * 1000

        record["latency_ms"] = round(elapsed, 2)
        record["prompt_tokens"] = response.get("prompt_tokens")
        record["completion_tokens"] = response.get(
            "completion_tokens"
        )

        raw_response = response.get("raw_response", "")

        try:
            validated = engine.validate_output(
                prompt_id,
                raw_response,
                version,
            )

            record["first_pass_schema_valid"] = True
            record["after_repair_schema_valid"] = True

            output = json_value(validated)
            record["first_pass_output"] = output
            record["final_output"] = output

        except Exception as first_error:
            record["first_pass_error"] = str(first_error)
            record["repair_attempted"] = True

            output_schema_path = prompt_definition["output_schema"]
            output_model = engine.load_schema(output_schema_path)
            schema_description = json.dumps(
                output_model.model_json_schema(),
                indent=2,
            )

            repair_prompt = f"""
Your previous response failed output validation.

Original task:
{rendered_prompt}

Previous response:
{raw_response}

Validation error:
{first_error}

Required JSON schema:
{schema_description}

Return a corrected JSON object only.
Do not include Markdown fences or explanations.
Do not invent information that is absent from the original input.
"""

            try:
                repair_response = run_model_call(
                    client,
                    repair_prompt,
                    params,
                )

                record["latency_ms"] += repair_response.get(
                    "latency_ms", 0
                ) if repair_response.get("latency_ms") else 0

                record["prompt_tokens"] = add_optional(
                    record["prompt_tokens"],
                    repair_response.get("prompt_tokens"),
                )
                record["completion_tokens"] = add_optional(
                    record["completion_tokens"],
                    repair_response.get("completion_tokens"),
                )

                repaired = engine.validate_output(
                    prompt_id,
                    repair_response.get("raw_response", ""),
                    version,
                )

                record["after_repair_schema_valid"] = True
                record["final_output"] = json_value(repaired)

            except Exception as repair_error:
                record["repair_error"] = str(repair_error)

        if record["final_output"] is not None:
            actual = record["final_output"]
            expected = expected_output(task, case["expected"])

            comparison = compare_output(
                task,
                actual,
                expected,
            )

            record["field_results"] = comparison["field_results"]
            record["field_accuracy"] = comparison["field_accuracy"]
            record["exact_match"] = comparison["exact_match"]

    except Exception as error:
        record["execution_error"] = str(error)

    return record


def add_optional(first, second):
    if first is None:
        return second
    if second is None:
        return first
    return first + second


def summarize(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped = {}

    for record in records:
        key = (
            record["prompt_id"],
            record["prompt_version"],
            record["provider"],
            record["model"],
            record["task"],
        )
        grouped.setdefault(key, []).append(record)

    summaries = []

    for key, items in grouped.items():
        evaluated = [item for item in items if not item["skipped"]]
        successful_first = [
            item for item in evaluated
            if item["first_pass_schema_valid"]
        ]
        successful_final = [
            item for item in evaluated
            if item["after_repair_schema_valid"]
        ]

        accuracies = [
            item["field_accuracy"]
            for item in evaluated
            if item["field_accuracy"] is not None
        ]

        exact_matches = [
            item["exact_match"]
            for item in evaluated
            if item["exact_match"] is not None
        ]

        latencies = [
            item["latency_ms"]
            for item in evaluated
            if item["latency_ms"] is not None
        ]

        prompt_tokens = [
            item["prompt_tokens"]
            for item in evaluated
            if item["prompt_tokens"] is not None
        ]

        completion_tokens = [
            item["completion_tokens"]
            for item in evaluated
            if item["completion_tokens"] is not None
        ]

        summaries.append({
            "prompt_id": key[0],
            "prompt_version": key[1],
            "provider": key[2],
            "model": key[3],
            "task": key[4],
            "cases_total": len(items),
            "cases_evaluated": len(evaluated),
            "cases_skipped": len(items) - len(evaluated),
            "first_pass_schema_valid": len(successful_first),
            "first_pass_schema_valid_rate": (
                len(successful_first) / len(evaluated)
                if evaluated else None
            ),
            "after_repair_schema_valid": len(successful_final),
            "after_repair_schema_valid_rate": (
                len(successful_final) / len(evaluated)
                if evaluated else None
            ),
            "mean_field_accuracy": (
                round(statistics.mean(accuracies), 4)
                if accuracies else None
            ),
            "exact_match_rate": (
                round(sum(exact_matches) / len(exact_matches), 4)
                if exact_matches else None
            ),
            "latency_p50_ms": percentile(latencies, 0.50),
            "latency_p95_ms": percentile(latencies, 0.95),
            "mean_prompt_tokens": (
                round(statistics.mean(prompt_tokens), 2)
                if prompt_tokens else None
            ),
            "mean_completion_tokens": (
                round(statistics.mean(completion_tokens), 2)
                if completion_tokens else None
            ),
        })

    return summaries


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate versioned IT service request prompts."
    )

    parser.add_argument(
        "--prompt-id",
        help="Evaluate only this prompt ID.",
    )
    parser.add_argument(
        "--version",
        help="Evaluate only this prompt version.",
    )
    parser.add_argument(
        "--model",
        help="Evaluate only this model ID.",
    )
    parser.add_argument(
        "--case-limit",
        type=int,
        help="Limit the number of golden cases for a test run.",
    )

    args = parser.parse_args()

    registry = PromptRegistry()
    engine = PromptEngine(registry)
    cases = load_cases()

    if args.case_limit:
        cases = cases[:args.case_limit]

    prompts = load_prompt_versions(
        registry,
        args.prompt_id,
        args.version,
    )

    if not prompts:
        raise SystemExit("No matching prompt definitions found.")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    all_records = []

    for prompt in prompts:
        prompt_id = prompt["id"]
        version = prompt["version"]
        task = PROMPT_TASKS[prompt_id]

        for variant in prompt["model_variants"]:
            provider = variant["provider"]
            model = variant["model"]

            if args.model and model != args.model:
                continue

            print(
                f"\nEvaluating {prompt_id} v{version} "
                f"with {provider}/{model}"
            )

            client = make_client(provider, model)

            for index, case in enumerate(cases, start=1):
                print(
                    f"  [{index}/{len(cases)}] "
                    f"{case['request_id']}",
                    end=" ... ",
                    flush=True,
                )

                record = evaluate_one(
                    engine,
                    registry,
                    client,
                    prompt,
                    task,
                    case,
                    provider,
                    model,
                )

                all_records.append(record)

                if record["skipped"]:
                    print("SKIPPED")
                elif record.get("execution_error"):
                    print("ERROR")
                elif record["after_repair_schema_valid"]:
                    status = (
                        "PASS"
                        if record["first_pass_schema_valid"]
                        else "REPAIRED"
                    )
                    print(status)
                else:
                    print("INVALID")

    if not all_records:
        raise SystemExit(
            "No evaluations were run. Check the prompt/model filters."
        )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    detail_path = RESULTS_DIR / f"case_results_{timestamp}.jsonl"
    summary_path = RESULTS_DIR / f"summary_{timestamp}.json"
    csv_path = RESULTS_DIR / f"summary_{timestamp}.csv"

    with detail_path.open("w", encoding="utf-8") as file:
        for record in all_records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    summaries = summarize(all_records)

    with summary_path.open("w", encoding="utf-8") as file:
        json.dump(summaries, file, indent=2, ensure_ascii=False)

    import csv

    if summaries:
        with csv_path.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(summaries[0].keys()),
            )
            writer.writeheader()
            writer.writerows(summaries)

    print("\n" + "=" * 65)
    print("EVALUATION COMPLETE")
    print("=" * 65)
    print("Detailed results:", detail_path)
    print("Summary JSON:", summary_path)
    print("Summary CSV:", csv_path)

    for summary in summaries:
        print(
            f"\n{summary['prompt_id']} v{summary['prompt_version']} "
            f"| {summary['model']}"
        )
        print(
            "First-pass schema validity:",
            summary["first_pass_schema_valid_rate"],
        )
        print(
            "After-repair schema validity:",
            summary["after_repair_schema_valid_rate"],
        )
        print(
            "Mean field accuracy:",
            summary["mean_field_accuracy"],
        )
        print("P50 latency:", summary["latency_p50_ms"])
        print("P95 latency:", summary["latency_p95_ms"])


if __name__ == "__main__":
    main()
