
import time
from typing import Any

import ollama


class OllamaClientError(Exception):
    """Raised when an Ollama model request fails."""


class OllamaModelClient:

    def __init__(self, model: str):
        self.model = model

    def generate_json(
        self,
        prompt: str,
        temperature: float = 0.0,
        top_p: float = 0.9,
        num_predict: int = 1000,
    ) -> dict[str, Any]:
        """Generate a JSON response and capture execution metrics."""

        start_time = time.perf_counter()

        try:
            response = ollama.chat(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                format="json",
                think=False,
                options={
                    "temperature": temperature,
                    "top_p": top_p,
                    "num_predict": num_predict,
                },
            )

        except Exception as exc:
            raise OllamaClientError(
                f"Ollama request failed for {self.model}: {exc}"
            ) from exc

        latency_ms = (time.perf_counter() - start_time) * 1000

        message = response.message.content or ""

        # Capture thinking separately for debugging.
        thinking = getattr(response.message, "thinking", None)

        return {
            "model": self.model,
            "raw_response": message,
            "thinking": thinking,
            "latency_ms": round(latency_ms, 2),
            "prompt_tokens": getattr(
                response, "prompt_eval_count", None
            ),
            "completion_tokens": getattr(
                response, "eval_count", None
            ),
            "total_duration_ns": getattr(
                response, "total_duration", None
            ),
        }
