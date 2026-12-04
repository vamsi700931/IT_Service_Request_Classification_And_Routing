import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from pydantic import ValidationError

from schemas.extractor import ExtractorOutput
from schemas.classifier import ClassifierOutput
from schemas.priority import PriorityOutput
from schemas.recommender import RecommenderOutput


DATASET_PATH = PROJECT_ROOT / "data" / "golden_cases.jsonl"


def validate_case(case):
    expected = case["expected"]
    request_id = case["request_id"]
    errors = []

    # Validate extraction output
    try:
        ExtractorOutput(
            request_id=request_id,
            summary=expected["summary"],
            affected_service=expected.get("affected_service"),
            symptoms=expected.get("symptoms", []),
            affected_users=expected.get("affected_users"),
            business_impact=expected.get("business_impact"),
            urgency=expected.get("urgency"),
            critical_service_affected=expected.get(
                "critical_service_affected"
            ),
            workaround_available=expected.get(
                "workaround_available", "UNKNOWN"
            ),
            missing_information=expected.get(
                "missing_information", []
            ),
        )
    except (ValidationError, KeyError) as exc:
        errors.append(f"Extractor: {exc}")

    # Validate classification output
    try:
        ClassifierOutput(
            request_id=request_id,
            category=expected["category"],
            scope=expected["scope"],
            confidence=expected["confidence"],
            rationale=expected["rationale"],
            clarification_question=expected.get(
                "clarification_question"
            ),
        )
    except (ValidationError, KeyError) as exc:
        errors.append(f"Classifier: {exc}")

    # Only in-scope cases with a determined priority
    # should have priority and recommendation outputs.
    if expected.get("scope") == "IN_SCOPE":
        try:
            PriorityOutput(
                request_id=request_id,
                priority=expected["priority"],
                rationale=expected["priority_rationale"],
                escalation_required=expected["escalation_required"],
                confidence=expected["confidence"],
            )
        except (ValidationError, KeyError) as exc:
            errors.append(f"Priority: {exc}")

        try:
            RecommenderOutput(
                request_id=request_id,
                assigned_team=expected["assigned_team"],
                recommended_action=expected["recommended_action"],
                escalation_recipient=expected["escalation_recipient"],
                escalation_required=expected["escalation_required"],
                confidence=expected["confidence"],
            )
        except (ValidationError, KeyError) as exc:
            errors.append(f"Recommender: {exc}")

    return errors


def main():
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Golden dataset not found: {DATASET_PATH}"
        )

    cases = []

    with DATASET_PATH.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if line.strip():
                try:
                    cases.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    print(f"Invalid JSON at line {line_number}: {exc}")
                    return

    print(f"Loaded {len(cases)} golden cases.")
    print("Starting Pydantic validation...\n")

    total_errors = 0

    for case in cases:
        errors = validate_case(case)

        if errors:
            total_errors += len(errors)
            print(f"FAIL: {case.get('request_id')}")
            for error in errors:
                print(f"  - {error}")
        else:
            print(f"PASS: {case['request_id']}")

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Total cases: {len(cases)}")
    print(f"Cases with no validation errors: "
          f"{sum(not validate_case(case) for case in cases)}")
    print(f"Total validation errors: {total_errors}")

    if total_errors:
        raise SystemExit(1)

    print("\nAll applicable expected outputs passed validation.")


if __name__ == "__main__":
    main()