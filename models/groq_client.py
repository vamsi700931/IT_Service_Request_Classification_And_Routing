
import os
import time

from groq import Groq, APIError


class GroqModelClientError(Exception):
    """Raised when Groq model inference fails."""

    def __init__(
        self,
        message,
        status_code=None,
        response_headers=None,
        retry_after=None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.response_headers = response_headers or {}
        self.retry_after = retry_after


class GroqModelClient:

    RATE_LIMIT_HEADERS = [
        "x-ratelimit-limit-requests",
        "x-ratelimit-remaining-requests",
        "x-ratelimit-reset-requests",
        "x-ratelimit-limit-tokens",
        "x-ratelimit-remaining-tokens",
        "x-ratelimit-reset-tokens",
        "retry-after",
    ]

    def __init__(self, model="openai/gpt-oss-20b"):
        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise GroqModelClientError(
                "GROQ_API_KEY environment variable is not configured."
            )

        self.model = model
        self.client = Groq(api_key=api_key)

    def _extract_rate_limit_headers(self, headers):
        """Extract useful rate-limit headers without exposing credentials."""

        if not headers:
            return {}

        result = {}

        for name in self.RATE_LIMIT_HEADERS:
            value = headers.get(name)
            if value is not None:
                result[name] = value

        return result

    def generate_json(
        self,
        prompt,
        temperature=0.0,
        top_p=0.9,
        num_predict=500,
    ):
        start_time = time.perf_counter()

        try:
            request_params = {
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                "temperature": temperature,
                "top_p": top_p,
                "max_completion_tokens": num_predict,
                "reasoning_effort": "low",
                "reasoning_format": "hidden",
            }

            # Qwen: evaluator handles JSON parsing and validation.
            # Other Groq models retain server-side JSON enforcement.
            if "qwen" not in self.model.lower():
                request_params["response_format"] = {
                    "type": "json_object"
                }

            # Use raw response so HTTP headers are available.
            raw_response = (
                self.client.chat.completions
                .with_raw_response
                .create(**request_params)
            )

            response_headers = self._extract_rate_limit_headers(
                raw_response.headers
            )

            response = raw_response.parse()

            latency_ms = (
                time.perf_counter() - start_time
            ) * 1000

            message = response.choices[0].message.content or ""
            usage = response.usage

            return {
                "model": self.model,
                "raw_response": message,
                "latency_ms": round(latency_ms, 2),

                "prompt_tokens": (
                    usage.prompt_tokens if usage else None
                ),
                "completion_tokens": (
                    usage.completion_tokens if usage else None
                ),

                "total_duration_ns": None,

                # Additional diagnostic information.
                "rate_limit_headers": response_headers,
                "http_status_code": raw_response.status_code,
            }

        except APIError as exc:
            response = getattr(exc, "response", None)

            headers = (
                response.headers
                if response is not None
                else {}
            )

            extracted_headers = self._extract_rate_limit_headers(
                headers
            )

            status_code = getattr(exc, "status_code", None)

            retry_after = extracted_headers.get("retry-after")

            raise GroqModelClientError(
                message=f"Groq API request failed: {exc}",
                status_code=status_code,
                response_headers=extracted_headers,
                retry_after=retry_after,
            ) from exc

        except Exception as exc:
            raise GroqModelClientError(
                f"Groq inference failed: {exc}"
            ) from exc
