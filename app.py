"""
Web server for py_Tutor.

Serves the web UI from ./web and exposes JSON / SSE endpoints backed by
StudentTutor (concise JSON mode) and PersonalTutorSession (multi-turn Socratic mode).
"""

from __future__ import annotations

import json
import os
import threading
import uuid
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional

from personal_tutor.personal_tutor import PersonalTutorSession
from tutor import StudentTutor

ROOT_DIR = Path(__file__).resolve().parent
WEB_DIR = ROOT_DIR / "web"

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".json": "application/json; charset=utf-8",
}

MAX_SESSIONS = 100
_sessions_lock = threading.Lock()
_sessions: Dict[str, PersonalTutorSession] = {}
_tutor_lock = threading.Lock()
_student_tutor: Optional[StudentTutor] = None


def _get_student_tutor() -> StudentTutor:
    """Lazily initialize and return the shared StudentTutor instance."""
    global _student_tutor
    with _tutor_lock:
        if _student_tutor is None:
            _student_tutor = StudentTutor()
        return _student_tutor


def _get_or_create_session(session_id: Optional[str]) -> tuple[str, PersonalTutorSession]:
    """Return an existing Socratic session or create a new one."""
    with _sessions_lock:
        if session_id and session_id in _sessions:
            return session_id, _sessions[session_id]

        new_id = session_id or uuid.uuid4().hex
        if len(_sessions) >= MAX_SESSIONS:
            oldest_key = next(iter(_sessions))
            del _sessions[oldest_key]
        session = PersonalTutorSession()
        _sessions[new_id] = session
        return new_id, session


def _reset_session(session_id: Optional[str]) -> None:
    """Remove a Socratic session if present."""
    if not session_id:
        return
    with _sessions_lock:
        _sessions.pop(session_id, None)


class TutorHTTPHandler(BaseHTTPRequestHandler):
    """HTTP request handler serving the web UI and tutor API endpoints."""

    server_version = "PyTutorHTTP/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        # Keep terminal logs concise.
        print(f"[{self.address_string()}] {format % args}")

    def _send_json(self, status: HTTPStatus, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> Optional[Dict[str, Any]]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Content-Length header."})
            return None

        if length <= 0 or length > 1_000_000:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Request body missing or too large."})
            return None

        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON body."})
            return None

        if not isinstance(data, dict):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "JSON payload must be an object."})
            return None
        return data

    def _send_sse(self, event: str, data: Dict[str, Any]) -> None:
        message = f"event: {event}\ndata: {json.dumps(data)}\n\n".encode("utf-8")
        self.wfile.write(message)
        self.wfile.flush()

    def _serve_static(self, rel_path: str) -> None:
        clean_path = "index.html" if rel_path in ("", "/") else rel_path.lstrip("/")
        candidate = (WEB_DIR / clean_path).resolve()
        if not candidate.is_relative_to(WEB_DIR.resolve()) or not candidate.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})
            return

        content = candidate.read_bytes()
        content_type = CONTENT_TYPES.get(candidate.suffix.lower(), "application/octet-stream")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return
        self._serve_static(path)

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        payload = self._read_json_body()
        if payload is None:
            return

        if path == "/api/quick-ask":
            question = str(payload.get("question", "")).strip()
            if not question:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Question cannot be empty."})
                return
            try:
                tutor = _get_student_tutor()
                result = tutor.ask(question)
                self._send_json(HTTPStatus.OK, {"result": result})
            except Exception as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
            return

        if path == "/api/socratic/reset":
            session_id = payload.get("session_id")
            _reset_session(str(session_id) if session_id else None)
            self._send_json(HTTPStatus.OK, {"reset": True})
            return

        if path == "/api/socratic/chat":
            message = str(payload.get("message", "")).strip()
            if not message:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Message cannot be empty."})
                return

            session_id = payload.get("session_id")
            try:
                resolved_id, session = _get_or_create_session(
                    str(session_id) if session_id else None
                )
            except Exception as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
                return

            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()

            try:
                self._send_sse("session", {"session_id": resolved_id})
                for chunk in session.send_message_stream(message):
                    self._send_sse("chunk", {"text": chunk})
                self._send_sse("done", {})
            except BrokenPipeError:
                pass
            except Exception as exc:
                try:
                    self._send_sse("error", {"error": str(exc)})
                except BrokenPipeError:
                    pass
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown API endpoint."})


def main() -> None:
    """Start the local py_Tutor web server."""
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), TutorHTTPHandler)
    print(f"py_Tutor web UI running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down py_Tutor server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
