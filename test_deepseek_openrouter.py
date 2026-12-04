
import json

from models.ollama_client import OllamaModelClient


def main():
    print("=" * 60)
    print("DEEPSEEK R1 1.5B - OLLAMA INFERENCE TEST")
    print("=" * 60)

    client = OllamaModelClient(model="deepseek-r1:1.5b")

    prompt = """
    You are a JSON response generator.

    Return exactly this JSON object:
    {
        "status": "ok",
        "model": "deepseek"
    }

    Requirements:
    - Do not explain your answer.
    - Do not include reasoning.
    - Do not use Markdown.
    - Return only the JSON object.
    """

    response = client.generate_json(
        prompt=prompt,
        temperature=0.0,
        top_p=0.9,
        num_predict=512,
    )

    raw_response = response["raw_response"]

    print("\nMODEL:", response["model"])
    print("LATENCY:", response["latency_ms"], "ms")
    print("PROMPT TOKENS:", response["prompt_tokens"])
    print("COMPLETION TOKENS:", response["completion_tokens"])
    print("RAW RESPONSE:", repr(raw_response))
    print("THINKING:", repr(response.get("thinking")))

    print("\nJSON VALIDATION")

    try:
        parsed = json.loads(raw_response)

        if not isinstance(parsed, dict):
            raise ValueError("Response is not a JSON object.")

        if parsed.get("status") != "ok":
            raise ValueError("Unexpected status value.")

        if parsed.get("model") != "deepseek":
            raise ValueError("Unexpected model value.")

        print("PASS")
        print(json.dumps(parsed, indent=2))

    except (json.JSONDecodeError, ValueError) as exc:
        print("FAIL")
        print("Reason:", exc)

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
