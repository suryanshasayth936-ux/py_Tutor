"""
Personal Tutor Module (Interactive Multi-Turn Socratic Tutor)

A friendly, patient, and clear personal tutor powered by Gemini API.
Features:
- Does NOT give the final answer right away.
- Displays internal reasoning under '### Thinking Process' or '### Step-by-Step Logic'.
- Breaks the problem down into small, manageable parts.
- Asks a single, guiding question to help the student solve each step themselves.
- Maintains multi-turn conversation context across the entire session.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Generator, Optional

from google import genai
from google.genai import types
from google.genai.errors import APIError


def _load_api_key_from_dotenv() -> Optional[str]:
    """Read GEMINI_API_KEY from a local .env file in the module or project root."""
    for base in (Path(__file__).resolve().parent, Path(__file__).resolve().parent.parent):
        env_path = base / ".env"
        if not env_path.is_file():
            continue
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            if key.strip() == "GEMINI_API_KEY":
                return value.strip().strip('"').strip("'")
    return None

TUTOR_SYSTEM_INSTRUCTION = """You are a friendly, patient, and clear personal tutor.

When the student asks a question or shares a problem:
1. Do NOT give the student the final answer right away.
2. Think through the problem step-by-step yourself first, and show your internal reasoning process clearly under a "### Thinking Process" or "### Step-by-Step Logic" section.
3. Based on that logic, break the problem down into small, manageable parts.
4. Ask the student a single, guiding question to help them solve the very first step themselves.
5. Wait for the student's response before moving to the next step. If their response is correct, validate them warmly and guide them to the next small step. If their response has an error, gently guide them to spot the mistake without judging or revealing the answer.
"""


class PersonalTutorSession:
    """Manages an ongoing multi-turn interactive tutoring session."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gemini-3.5-flash-lite",
        temperature: float = 0.3,
    ) -> None:
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or _load_api_key_from_dotenv()
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY is not set. Export GEMINI_API_KEY or add it to a .env file."
            )
        self.model = model
        self.client = genai.Client(api_key=self.api_key)
        self.config = types.GenerateContentConfig(
            system_instruction=TUTOR_SYSTEM_INSTRUCTION,
            temperature=temperature,
        )
        self.chat = self.client.chats.create(
            model=self.model,
            config=self.config,
        )

    def send_message(self, message: str, max_retries: int = 3) -> str:
        """Sends a message to the tutor and returns the complete text response."""
        for attempt in range(1, max_retries + 1):
            try:
                response = self.chat.send_message(message)
                return response.text or ""
            except APIError as exc:
                if attempt < max_retries:
                    time.sleep(attempt * 1.5)
                else:
                    raise RuntimeError(f"API Error during chat: {exc}") from exc
            except Exception as exc:
                raise RuntimeError(f"Unexpected error: {exc}") from exc

        return ""

    def send_message_stream(
        self, message: str
    ) -> Generator[str, None, None]:
        """Sends a message and yields streaming text chunks as they arrive."""
        try:
            for chunk in self.chat.send_message_stream(message):
                if chunk.text:
                    yield chunk.text
        except Exception as exc:
            yield f"\n[Error streaming response: {exc}]"


def run_cli() -> None:
    """Runs the personal tutor in an interactive terminal session."""
    print("=" * 70)
    print("🌟 Welcome to Your Personal Socratic Tutor 🌟")
    print("Friendly • Patient • Step-by-Step Guidance")
    print("Type 'exit' or 'quit' to end the session.")
    print("=" * 70)

    try:
        session = PersonalTutorSession()
    except Exception as e:
        print(f"Failed to initialize session: {e}", file=sys.stderr)
        return

    print("\nTutor: Hello! I'm here to work through problems with you together.")
    print("What would you like to work on today?\n")

    while True:
        try:
            student_input = input("You > ").strip()
            if not student_input:
                continue

            if student_input.lower() in ("exit", "quit", "q"):
                print("\nTutor: Great job today! Keep practicing and see you next time! 👋")
                break

            print("\nTutor is thinking...\n")
            print("=" * 50)
            full_response = ""
            for chunk in session.send_message_stream(student_input):
                sys.stdout.write(chunk)
                sys.stdout.flush()
                full_response += chunk
            print("\n" + "=" * 50 + "\n")

        except (KeyboardInterrupt, EOFError):
            print("\nTutor: Session ended. Take care!")
            break


if __name__ == "__main__":
    run_cli()
