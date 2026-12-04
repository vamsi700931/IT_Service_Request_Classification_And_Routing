
import json
import os
import time
import urllib.error
import urllib.request


SILICONFLOW_BASE_URL = "https://api.siliconflow.com/v1"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

TEST_MESSAGE = (
    "You are an IT support assistant. "
    "Classify this request in one short sentence: "
    "'My laptop cannot connect to the office Wi-Fi.'"
)


def post_json(url, api_key, payload):
    """Send an authenticated JSON POST request."""
    body = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    start = time.perf_counter()

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))

        latency = round((time.perf_counter() - start) * 1000, 2)
        return result, latency

    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"HTTP {exc.code}: {error_body[:1000]}"
        ) from exc

    except Exception as exc:
        raise RuntimeError(str(exc)) from exc


def test_groq_gpt_oss():
    """Test GPT-OSS 20B through Groq."""
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        print("\n[SKIPPED] Groq: GROQ_API_KEY is not set.")
        return

    model = "openai/gpt-oss-20b"

    print(f"\nTesting Groq model: {model}")

    result, latency = post_json(
        f"{GROQ_BASE_URL}/chat/completions",
        api_key,
        {
            "model": model,
            "messages": [
                {"role": "user", "content": TEST_MESSAGE}
            ],
            "max_tokens": 120,
            "temperature": 0,
        },
    )

    answer = result["choices"][0]["message"]["content"]
    usage = result.get("usage", {})

    print("[PASS] Groq GPT-OSS 20B")
    print(f"Latency: {latency} ms")
    print(f"Response: {answer}")
    print(f"Token usage: {usage}")


def get_siliconflow_models(api_key):
    """Retrieve model IDs available to this SiliconFlow account."""
    request = urllib.request.Request(
        f"{SILICONFLOW_BASE_URL}/models",
        headers={"Authorization": f"Bearer {api_key}"},
        method="GET",
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))

        return [
            item["id"]
            for item in result.get("data", [])
            if item.get("id")
        ]

    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Could not retrieve SiliconFlow models. "
            f"HTTP {exc.code}: {error_body[:1000]}"
        ) from exc


def select_model(model_ids, family):
    """Select a suitable chat model from the account's model list."""
    family_ids = [
        model_id for model_id in model_ids
        if family.lower() in model_id.lower()
    ]

    # Prefer instruction/chat models and avoid unrelated model types.
    excluded_terms = (
        "embedding", "reranker", "vl-", "vision",
        "audio", "image", "coder", "math"
    )

    chat_ids = [
        model_id for model_id in family_ids
        if not any(term in model_id.lower() for term in excluded_terms)
    ]

    if family.lower() == "deepseek":
        preferred = [
            model_id for model_id in chat_ids
            if "r1" in model_id.lower()
        ]
        if preferred:
            return preferred[0]

    if family.lower() == "qwen":
        preferred = [
            model_id for model_id in chat_ids
            if "instruct" in model_id.lower()
            or "chat" in model_id.lower()
        ]
        if preferred:
            return preferred[0]

    return chat_ids[0] if chat_ids else None


def test_siliconflow_model(api_key, model, family):
    """Test one SiliconFlow model."""
    print(f"\nTesting SiliconFlow {family}: {model}")

    result, latency = post_json(
        f"{SILICONFLOW_BASE_URL}/chat/completions",
        api_key,
        {
            "model": model,
            "messages": [
                {"role": "user", "content": TEST_MESSAGE}
            ],
            "max_tokens": 120,
            "temperature": 0,
        },
    )

    answer = result["choices"][0]["message"]["content"]
    usage = result.get("usage", {})

    print(f"[PASS] SiliconFlow {family}")
    print(f"Latency: {latency} ms")
    print(f"Response: {answer}")
    print(f"Token usage: {usage}")


def main():
    print("=" * 65)
    print("HOSTED MODEL CONNECTIVITY TEST")
    print("=" * 65)

    results = {
        "Groq GPT-OSS 20B": "NOT TESTED",
        "SiliconFlow Qwen": "NOT TESTED",
        "SiliconFlow DeepSeek": "NOT TESTED",
    }

    try:
        test_groq_gpt_oss()
        if os.getenv("GROQ_API_KEY"):
            results["Groq GPT-OSS 20B"] = "PASSED"
    except Exception as exc:
        results["Groq GPT-OSS 20B"] = "FAILED"
        print(f"[FAILED] Groq GPT-OSS 20B: {exc}")

    siliconflow_key = os.getenv("SILICONFLOW_API_KEY")

    if not siliconflow_key:
        print("\n[SKIPPED] SiliconFlow: SILICONFLOW_API_KEY is not set.")
    else:
        try:
            model_ids = get_siliconflow_models(siliconflow_key)
            print(f"\nSiliconFlow models available: {len(model_ids)}")

            for family in ("Qwen", "DeepSeek"):
                model = select_model(model_ids, family)

                if not model:
                    results[f"SiliconFlow {family}"] = "MODEL NOT FOUND"
                    print(f"\n[NOT FOUND] No suitable {family} chat model.")
                    continue

                try:
                    test_siliconflow_model(
                        siliconflow_key, model, family
                    )
                    results[f"SiliconFlow {family}"] = f"PASSED ({model})"
                except Exception as exc:
                    results[f"SiliconFlow {family}"] = "FAILED"
                    print(f"[FAILED] {family}: {exc}")

        except Exception as exc:
            print(f"\n[FAILED] SiliconFlow model discovery: {exc}")
            results["SiliconFlow Qwen"] = "NOT TESTED"
            results["SiliconFlow DeepSeek"] = "NOT TESTED"

    print("\n" + "=" * 65)
    print("FINAL RESULTS")
    print("=" * 65)

    for name, status in results.items():
        print(f"{name}: {status}")


if __name__ == "__main__":
    main()
