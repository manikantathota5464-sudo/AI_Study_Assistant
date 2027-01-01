"""
llm.py - Helper functions for talking to the real Google Gemini API.

What it is:
    The bridge between our Python code and Google's Gemini language model
    using the official `google-genai` Python SDK.
Why we need it:
    Instead of repeating Gemini setup and error handling in every tool,
    all tools simply call `ask_llm()` or `ask_llm_json()` from this file.
"""

import json
import os
import re
import time

from google import genai
from google.genai import errors, types

import config


class LLMError(Exception):
    """Custom error raised when calling the Google Gemini API fails."""


def _get_client() -> genai.Client:
    """Create and return an authenticated Google GenAI client."""
    is_valid, message = config.validate_config()
    if not is_valid:
        raise LLMError(message)

    api_key = os.getenv("GEMINI_API_KEY", config.GEMINI_API_KEY).strip()
    # HttpOptions timeout is measured in milliseconds (60,000 ms = 60 seconds).
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=60_000),
    )


def _format_history(history: list[dict] | None) -> list[types.Content]:
    """
    Convert recent chat history into the format Gemini expects:
    a list of Content objects with role "user" or "model".
    """
    if not history:
        return []

    formatted: list[types.Content] = []
    # Keep only the most recent messages so prompts stay fast and focused.
    for msg in history[-config.MAX_HISTORY_MESSAGES :]:
        role = msg.get("role")
        content = msg.get("content", "")
        if role not in ("user", "assistant") or not isinstance(content, str):
            continue
        cleaned = content.strip()
        if not cleaned:
            continue

        # Gemini uses "model" instead of "assistant" for AI replies.
        gemini_role = "model" if role == "assistant" else "user"
        formatted.append(
            types.Content(
                role=gemini_role,
                parts=[types.Part.from_text(text=cleaned)],
            )
        )

    return formatted


def _supports_temperature(model_name: str) -> bool:
    """
    Check whether a model accepts the `temperature` sampling parameter.
    Newer Gemini models (e.g., gemini-3.6+, gemini-3.8+) deprecate temperature.
    """
    normalized = model_name.lower().strip()
    match = re.match(r"^gemini-(\d+)\.(\d+)", normalized)
    if match:
        major, minor = int(match.group(1)), int(match.group(2))
        if (major, minor) >= (3, 6):
            return False
    return True


def _strip_code_fences(text: str) -> str:
    """Remove accidental ```json ... ``` markdown fences around JSON output."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _list_available_models(client: genai.Client, limit: int = 6) -> list[str]:
    """Fetch a short list of Gemini models available to the user's API key."""
    available: list[str] = []
    try:
        for model in client.models.list():
            name = getattr(model, "name", "") or ""
            actions = getattr(model, "supported_actions", None) or []
            if "generateContent" in actions and "gemini" in name.lower():
                short_name = name.removeprefix("models/")
                available.append(short_name)
                if len(available) >= limit:
                    break
    except Exception:
        # If listing models fails, just return an empty list without hiding the main error.
        return []
    return available


def _format_api_error(exc: errors.APIError, client: genai.Client | None = None) -> str:
    """Translate Gemini APIError responses into clear, beginner-friendly messages."""
    status_code = getattr(exc, "code", None)
    status_text = str(getattr(exc, "status", "") or "").upper()
    message = str(getattr(exc, "message", None) or exc)
    lower_msg = message.lower()

    # 1. Invalid or unauthorized API key
    if (
        status_code in (401, 403)
        or status_text in ("UNAUTHENTICATED", "PERMISSION_DENIED")
        or "api key not valid" in lower_msg
        or "api_key_invalid" in lower_msg
    ):
        return (
            "Invalid or unauthorized Gemini API key. Please check `GEMINI_API_KEY` "
            "in your `.env` file and make sure it is active in Google AI Studio.\n\n"
            f"Details: HTTP `{status_code or 'unknown'}` — {message}"
        )

    # 2. Quota or rate limit reached
    if status_code == 429 or status_text == "RESOURCE_EXHAUSTED" or "quota" in lower_msg:
        return (
            "Gemini API quota or rate limit reached. Please wait a moment and try again, "
            "or check your usage limits in Google AI Studio.\n\n"
            f"Details: HTTP `{status_code or 429}` — {message}"
        )

    # 3. Unsupported or unavailable model name
    if (
        status_code == 404
        or status_text == "NOT_FOUND"
        or ("model" in lower_msg and ("not found" in lower_msg or "not supported" in lower_msg))
    ):
        hint = ""
        if client is not None:
            models = _list_available_models(client)
            if models:
                hint = "\n\nAvailable models for your key: " + ", ".join(f"`{m}`" for m in models)
        return (
            f"The configured Gemini model (`{config.GEMINI_MODEL}`) is not found or not supported "
            "for your API key. Update `GEMINI_MODEL` in your `.env` file to a supported model."
            f"{hint}\n\nDetails: HTTP `{status_code or 404}` — {message}"
        )

    # 4. Any other Gemini API error
    return (
        f"Gemini returned an API error (HTTP `{status_code or 'unknown'}`, "
        f"status=`{status_text or 'unknown'}`): {message}"
    )


def _generate_content(
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    history: list[dict] | None = None,
    use_json: bool = False,
) -> str:
    """Send messages to Gemini and handle common API and network errors in one place."""
    client = _get_client()

    contents = _format_history(history)
    contents.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=user_prompt)],
        )
    )

    config_args: dict = {"system_instruction": system_prompt}
    if _supports_temperature(config.GEMINI_MODEL):
        config_args["temperature"] = temperature
    if use_json:
        config_args["response_mime_type"] = "application/json"

    generation_config = types.GenerateContentConfig(**config_args)

    response = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=config.GEMINI_MODEL,
                contents=contents,
                config=generation_config,
            )
            break
        except errors.APIError as exc:
            status_code = getattr(exc, "code", None)
            if attempt < 2 and status_code in (500, 503, 504):
                time.sleep(1.5 * (attempt + 1))
                continue
            raise LLMError(_format_api_error(exc, client=client)) from exc
        except (ConnectionError, TimeoutError, OSError) as exc:
            raise LLMError(
                "Network error while connecting to the Gemini API. "
                f"Please check your internet connection and try again. ({exc})"
            ) from exc
        except Exception as exc:
            exc_name = type(exc).__name__.lower()
            if "timeout" in exc_name or "connect" in exc_name or "network" in exc_name:
                raise LLMError(
                    "Network error while connecting to the Gemini API. "
                    f"Please check your internet connection and try again. ({exc})"
                ) from exc
            raise LLMError(f"Unexpected error while calling Gemini: {exc}") from exc

    reply = getattr(response, "text", None)
    if not reply or not reply.strip():
        raise LLMError("Gemini returned an empty response. Please try again.")

    return reply.strip()


def ask_llm(
    system_prompt: str,
    user_prompt: str,
    temperature: float | None = None,
    history: list[dict] | None = None,
) -> str:
    """
    Send a prompt to the Gemini model and return its text reply.

    Parameters:
        system_prompt: Instructions telling the AI how to behave.
        user_prompt:   The student's question or task.
        temperature:   Creativity level (optional; defaults to config value).
        history:       Previous chat messages for follow-up questions.
    """
    chosen_temp = config.GEMINI_TEMPERATURE if temperature is None else temperature
    return _generate_content(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=chosen_temp,
        history=history,
        use_json=False,
    )


def _parse_json_dict(raw_text: str) -> dict:
    """Parse a JSON object from Gemini output, cleaning fences or minor formatting noise."""
    cleaned = _strip_code_fences(raw_text)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        # Try extracting the outermost JSON object if extra prose surrounded it
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end <= start:
            raise
        candidate = cleaned[start : end + 1]
        # Remove trailing commas before } or ] if present
        candidate = re.sub(r",\s*([}\]])", r"\1", candidate)
        parsed = json.loads(candidate)

    if not isinstance(parsed, dict):
        raise LLMError("Expected a JSON object from Gemini, but got a different type.")
    return parsed


def ask_llm_json(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.0,
    history: list[dict] | None = None,
) -> dict:
    """
    Ask the Gemini model to return valid JSON and parse it into a Python dictionary.
    Retries once at temperature=0.0 if the first reply has malformed JSON.
    """
    if "json" not in system_prompt.lower():
        system_prompt = system_prompt + "\nAlways reply with valid JSON only."

    last_error: Exception | None = None
    for attempt in range(2):
        temp = temperature if attempt == 0 else 0.0
        raw_text = _generate_content(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temp,
            history=history,
            use_json=True,
        )
        try:
            return _parse_json_dict(raw_text)
        except json.JSONDecodeError as exc:
            last_error = exc

    raise LLMError(
        "The Gemini response was not valid JSON. Please try sending your request again."
    ) from last_error


def test_connection() -> tuple[bool, str]:
    """
    Run a tiny live check against the Gemini API to verify the key and model work.
    Never exposes the API key.
    """
    try:
        ask_llm(
            system_prompt="Reply briefly.",
            user_prompt="Reply with the single word: OK",
            temperature=0.0,
        )
        return (
            True,
            f"Connected to Google Gemini successfully! Model `{config.GEMINI_MODEL}` is ready.",
        )
    except LLMError as exc:
        return (False, str(exc))
