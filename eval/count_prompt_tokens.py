from pathlib import Path

import yaml
from transformers import AutoTokenizer


MODEL_NAME = "Qwen/Qwen3-8B"
PROMPT_DIR = Path("registry/prompts")


def main():
    print(f"Loading tokenizer: {MODEL_NAME}")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

    total_tokens = 0

    print("\nPROMPT TOKEN COUNT REPORT")
    print("=" * 65)

    for file_path in sorted(PROMPT_DIR.glob("*.yaml")):
        with file_path.open("r", encoding="utf-8") as file:
            prompt = yaml.safe_load(file)

        template = prompt["template"]

        token_ids = tokenizer.encode(
            template,
            add_special_tokens=False
        )

        token_count = len(token_ids)
        total_tokens += token_count

        print(f"\nPrompt ID : {prompt['id']}")
        print(f"Version   : {prompt['version']}")
        print(f"Tokens    : {token_count}")

        if token_count < 500:
            print("Status    : BELOW MINIMUM")
        else:
            print("Status    : PASSED")

    print("\n" + "=" * 65)
    print(f"TOTAL PROMPT TOKENS: {total_tokens}")
    print(f"MINIMUM REQUIRED   : 4000")

    if total_tokens >= 4000:
        print("COMBINED STATUS    : PASSED")
    else:
        print("COMBINED STATUS    : BELOW MINIMUM")

    if total_tokens < 4000 or any(
        tokenizer.encode(
            yaml.safe_load(file_path.read_text(encoding="utf-8"))["template"],
            add_special_tokens=False
        ).__len__() < 500
        for file_path in PROMPT_DIR.glob("*.yaml")
    ):
        print("\nAction required: Expand prompts that do not meet the limits.")


if __name__ == "__main__":
    main()