from __future__ import annotations

from dataclasses import asdict
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from frontend.page import render_chat_page
from shared.agent import PhaseThreeAgent, load_default_agent


def create_handler(agent: PhaseThreeAgent):
    class PhaseThreeHandler(BaseHTTPRequestHandler):
        server_version = "Phase3OnCallAgent/1.0"

        def log_message(self, format, *args):  # noqa: A003
            return

        def _send_bytes(self, status: int, content_type: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send_bytes(status, "application/json; charset=utf-8", body)

        def _send_html(self, status: int, html: str) -> None:
            self._send_bytes(status, "text/html; charset=utf-8", html.encode("utf-8"))

        def do_GET(self):  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/v3":
                self._send_html(200, render_chat_page())
                return

            self._send_json(404, {"error": "Not found"})

        def do_POST(self):  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path != "/v3/chat":
                self._send_json(404, {"error": "Not found"})
                return

            length = int(self.headers.get("Content-Length", "0"))
            try:
                raw_body = self.rfile.read(length)
                payload = json.loads(raw_body.decode("utf-8") or "{}")
            except json.JSONDecodeError:
                self._send_json(400, {"error": "Invalid JSON body"})
                return

            message = str(payload.get("message", ""))
            session_id = payload.get("sessionId")
            try:
                response = agent.answer(message, session_id=session_id)
            except ValueError as exc:
                self._send_json(400, {"error": str(exc)})
                return
            except FileNotFoundError as exc:
                self._send_json(400, {"error": str(exc)})
                return
            except Exception as exc:  # pragma: no cover - defensive path
                self._send_json(500, {"error": f"Phase 3 chat failed: {exc}"})
                return

            history = agent.get_session_history(response.session_id)
            self._send_json(
                200,
                {
                    "sessionId": response.session_id,
                    "answer": response.answer,
                    "toolTrace": [asdict(event) for event in response.tool_trace],
                    "sources": response.sources,
                    "usedModel": response.used_model,
                    "mode": response.mode,
                    "history": [
                        {
                            "role": turn.role,
                            "content": turn.content,
                            "toolTrace": [asdict(event) for event in turn.tool_trace],
                        }
                        for turn in history
                    ],
                },
            )

    return PhaseThreeHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8002,
    agent: PhaseThreeAgent | None = None,
) -> ThreadingHTTPServer:
    runtime_agent = agent or load_default_agent()
    handler = create_handler(runtime_agent)
    return ThreadingHTTPServer((host, port), handler)


def run_server(host: str = "127.0.0.1", port: int = 8002) -> None:
    server = create_server(host=host, port=port)
    try:
        print(f"Phase 3 On-Call agent server running at http://{host}:{port}/v3")
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
