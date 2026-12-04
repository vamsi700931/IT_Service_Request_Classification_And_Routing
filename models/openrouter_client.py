
import os
import time
import requests


class OpenRouterModelClientError(Exception):
    pass


class OpenRouterModelClient:
    def __init__(self, model="deepseek/deepseek-r1:free"):
        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:
            raise OpenRouterModelClientError(
                "OPENROUTER_API_KEY environment variable is missing."
            )

        self.model = model
        self.url = "https://openrouter.ai/api/v1/chat/completions"

        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost",
            "X-Title": "IT Service Request Classification Assignment",
        }

    def generate_json(
        self,
        prompt,
        temperature=0.0,
        top_p=0.9,
        num_predict=1000
    ):
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": (
                        prompt
                        + "\n\nReturn only a valid JSON object. "
                        "Do not include markdown fences or explanations."
                    ),
                }
            ],
            "max_tokens": num_predict,
            "stream": False,
        }

        start_time = time.perf_counter()

        try:
            response = requests.post(
                self.url,
                headers=self.headers,
                json=payload,
                timeout=180,
            )

            response.raise_for_status()
            data = response.json()

            raw_response = data["choices"][0]["message"]["content"]

            usage = data.get("usage", {})

            return {
                "model": data.get("model", self.model),
                "raw_response": raw_response,
                "latency_ms": round(
                    (time.perf_counter() - start_time) * 1000, 2
                ),
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_duration_ns": None,
            }

        except requests.RequestException as exc:
            detail = ""
            if getattr(exc, "response", None) is not None:
                detail = exc.response.text[:1500]

            raise OpenRouterModelClientError(
                f"OpenRouter API request failed: {exc}. {detail}"
            ) from exc

        except (KeyError, IndexError, ValueError) as exc:
            raise OpenRouterModelClientError(
                f"Unexpected OpenRouter response: {exc}"
            ) from exc
