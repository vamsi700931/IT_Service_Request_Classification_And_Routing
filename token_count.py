
from pathlib import Path
import csv
import yaml
from transformers import AutoTokenizer


PROMPT_DIR = Path("registry/prompts")
OUTPUT_CSV = Path("reports/prompt_token_counts.csv")

TOKENIZER_NAME = "Qwen/Qwen2.5-1.5B-Instruct"


def version_tuple(version):
    """Convert semantic version into a comparable tuple."""
    return tuple(int(part) for part in str(version).split("."))


def main():
    if not PROMPT_DIR.exists():
        raise FileNotFoundError(f"Prompt directory not found: {PROMPT_DIR}")

    print(f"Loading tokenizer: {TOKENIZER_NAME}")
    tokenizer = AutoTokenizer.from_pretrained(TOKENIZER_NAME)

    latest_prompts = {}

    for file_path in sorted(PROMPT_DIR.glob("*.yaml")):
        with file_path.open("r", encoding="utf-8") as file:
            data = yaml.safe_load(file)

        if not isinstance(data, dict):
            print(f"Skipping invalid YAML structure: {file_path.name}")
            continue

        prompt_id = data.get("id")
        version = data.get("version")
        template = data.get("template")

        if not prompt_id or not version or not isinstance(template, str):
            print(f"Skipping: required prompt_id/version/template missing in "
                  f"{file_path.name}")
            continue

        current = latest_prompts.get(prompt_id)

        if current is None or version_tuple(version) > version_tuple(
            current["version"]
        ):
            latest_prompts[prompt_id] = {
                "version": str(version),
                "template": template,
                "file": file_path.name,
            }

    if not latest_prompts:
        raise RuntimeError(
            "No prompts found. Check the YAML field names "
            "(prompt_id, version, template)."
        )

    results = []

    print("\nPROMPT TOKEN COUNT RESULTS")
    print("-" * 75)

    for prompt_id, prompt in sorted(latest_prompts.items()):
        token_count = len(
            tokenizer.encode(
                prompt["template"],
                add_special_tokens=False
            )
        )

        results.append({
            "prompt_id": prompt_id,
            "version": prompt["version"],
            "file": prompt["file"],
            "token_count": token_count,
            "minimum_500_pass": token_count >= 500,
        })

        print(f"\nPrompt ID : {prompt_id}")
        print(f"Version   : {prompt['version']}")
        print(f"File      : {prompt['file']}")
        print(f"Tokens    : {token_count}")
        print(f"500-token requirement: "
              f"{'PASS' if token_count >= 500 else 'FAIL'}")

    total_tokens = sum(row["token_count"] for row in results)
    all_individual_pass = all(
        row["minimum_500_pass"] for row in results
    )

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "prompt_id",
                "version",
                "file",
                "token_count",
                "minimum_500_pass",
            ],
        )
        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 75)
    print(f"Distinct prompts counted : {len(results)}")
    print(f"Combined prompt tokens   : {total_tokens}")
    print(f"Every prompt >= 500      : "
          f"{'PASS' if all_individual_pass else 'FAIL'}")
    print(f"Combined >= 4,000        : "
          f"{'PASS' if total_tokens >= 4000 else 'FAIL'}")
    print(f"\nCSV report saved to: {OUTPUT_CSV}")

    if len(results) < 4:
        print("\nWARNING: Fewer than four distinct prompts were detected.")


if __name__ == "__main__":
    main()
