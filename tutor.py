"""
Student Tutor Module (Powered by Google Gemini API)

A minimal, robust, student-focused tutor designed according to strict constraints:
1. Answers in a single word, or a single line at most.
2. Returns strict JSON format: {"answer": "<result>"}.
3. Uses a lightweight, fast model (gemini-3.5-flash-lite) with automated retry/fallback.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import BaseModel, Field


def _load_api_key_from_dotenv() -> Optional[str]:
    """Read GEMINI_API_KEY from a local .env file if present."""
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.is_file():
        return None
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() == "GEMINI_API_KEY":
            return value.strip().strip('"').strip("'")
    return None

# System instruction defining the tutor persona and constraints
TUTOR_SYSTEM_INSTRUCTION = (
    "You are a concise, student-curated academic tutor. "
    "Your core task is to provide direct, accurate answers to student questions. "
    "MANDATORY CONSTRAINTS:\n"
    "1. Keep the answer strictly to a single word, or a single line at most.\n"
    "2. Do not include introductory filler, pleasantries, or multi-line explanations.\n"
    "3. Respond strictly in valid JSON format matching the schema."
)


class TutorResponse(BaseModel):
    """Pydantic schema enforcing structured JSON output from Gemini."""

    answer: str = Field(
        ...,
        description="The student-curated answer, constrained to a single word or single line at most.",
    )


class StudentTutor:
    """A resilient student tutor client powered by Gemini."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        primary_model: str = "gemini-3.5-flash-lite",
        fallback_model: str = "gemini-3.8-flash",
    ) -> None:
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or _load_api_key_from_dotenv()
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY is not set. Export GEMINI_API_KEY or add it to a .env file."
            )
        self.primary_model = primary_model
        self.fallback_model = fallback_model
        self.client = genai.Client(api_key=self.api_key)

    def ask(self, question: str, max_retries: int = 3) -> Dict[str, Any]:
        """
        Sends the student's question to Gemini and returns a parsed JSON dictionary.

        Example return:
            {"answer": "4"}
        """
        raw_json_str = self.ask_raw(question, max_retries=max_retries)
        try:
            return json.loads(raw_json_str)
        except json.JSONDecodeError:
            # Fallback guarantee to ensure valid JSON output at all times
            clean_text = raw_json_str.strip().strip("`").replace("json", "").strip()
            return {"answer": clean_text}

    def ask_raw(self, question: str, max_retries: int = 3) -> str:
        """
        Queries Gemini and returns the JSON string adhering to the schema.
        Includes exponential backoff and automatic fallback across lightweight models.
        """
        models_to_try = [self.primary_model, self.fallback_model]

        config = types.GenerateContentConfig(
            system_instruction=TUTOR_SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=TutorResponse,
            temperature=0.0,
        )

        last_error = None
        for model in models_to_try:
            for attempt in range(1, max_retries + 1):
                try:
                    response = self.client.models.generate_content(
                        model=model,
                        contents=question,
                        config=config,
                    )
                    if response.text:
                        return response.text.strip()
                except APIError as exc:
                    last_error = exc
                    # Backoff on transient 503 or 429 errors
                    if attempt < max_retries:
                        sleep_time = attempt * 1.5
                        time.sleep(sleep_time)
                except Exception as exc:
                    last_error = exc
                    break

        raise RuntimeError(
            f"Failed to obtain answer from tutor after retries. Last error: {last_error}"
        )


def main() -> None:
    """CLI entry point for running the tutor interactively or via arguments."""
    tutor = StudentTutor()

    # Check if a question was passed directly as command-line arguments
    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])
        result = tutor.ask(question)
        print(json.dumps(result, indent=2))
        return

    # Interactive REPL mode
    print("=" * 60)
    print("🎓 Student Tutor (Gemini AI)")
    print("Constraints: Answer in single word/line, output JSON format.")
    print("Type 'exit' or 'quit' to close.")
    print("=" * 60)

    while True:
        try:
            question = input("\nStudent > ").strip()
            if not question:
                continue
            if question.lower() in ("exit", "quit", "q"):
                print("Goodbye!")
                break

            response = tutor.ask(question)
            print("Tutor   > " + json.dumps(response))
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break
        except Exception as err:
            print(f"Error: {err}", file=sys.stderr)


if __name__ == "__main__":
    main()
