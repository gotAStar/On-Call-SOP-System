from __future__ import annotations

from dataclasses import asdict
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socket import timeout as SocketTimeout
from urllib.parse import urlparse

from frontend.page import render_chat_page
from shared.agent import PhaseThreeAgent, load_default_agent


def serialize_tool_trace_event(event) -> dict:
    return {
        "type": event.type,
        "tool": event.tool,
        "input": event.input,
        "outputPreview": event.output_preview,
    }


def serialize_turn(turn) -> dict:
    return {
        "role": turn.role,
        "content": turn.content,
        "toolTrace": [serialize_tool_trace_event(event) for event in turn.tool_trace],
    }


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

        def _read_json_body(self) -> dict:
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length)
            return json.loads(raw_body.decode("utf-8") or "{}")

        def _write_ndjson_event(self, payload: dict) -> None:
            chunk = json.dumps(payload, ensure_ascii=False).encode("utf-8") + b"\n"
            self.wfile.write(chunk)
            self.wfile.flush()

        def do_GET(self):  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/v3":
                self._send_html(200, render_chat_page())
                return
            if parsed.path == "/v3/history":
                self._send_json(
                    200,
                    {
                        "sessions": [
                            {
                                "sessionId": summary.session_id,
                                "title": summary.title,
                                "preview": summary.preview,
                                "turnCount": summary.turn_count,
                            }
                            for summary in agent.list_session_summaries()
                        ]
                    },
                )
                return
            if parsed.path.startswith("/v3/history/"):
                session_id = parsed.path.removeprefix("/v3/history/").strip()
                detail = agent.get_session_detail(session_id)
                if detail is None:
                    self._send_json(404, {"error": "Session not found"})
                    return
                self._send_json(
                    200,
                    {
                        "sessionId": detail.session_id,
                        "history": [serialize_turn(turn) for turn in detail.history],
                        "toolTrace": [serialize_tool_trace_event(event) for event in detail.latest_tool_trace],
                    },
                )
                return

            self._send_json(404, {"error": "Not found"})

        def do_POST(self):  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/v3/chat/stream":
                try:
                    payload = self._read_json_body()
                except json.JSONDecodeError:
                    self._send_json(400, {"error": "Invalid JSON body"})
                    return

                message = str(payload.get("message", ""))
                session_id = payload.get("sessionId")
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()

                try:
                    response = agent.answer(
                        message,
                        session_id=session_id,
                        event_callback=self._write_ndjson_event,
                    )
                    history = agent.get_session_history(response.session_id)
                    self._write_ndjson_event(
                        {
                            "type": "history_snapshot",
                            "sessionId": response.session_id,
                            "history": [serialize_turn(turn) for turn in history],
                        }
                    )
                except ValueError as exc:
                    self._write_ndjson_event({"type": "error", "error": str(exc), "status": 400})
                except FileNotFoundError as exc:
                    self._write_ndjson_event({"type": "error", "error": str(exc), "status": 400})
                except (BrokenPipeError, ConnectionResetError, SocketTimeout):
                    return
                except Exception as exc:  # pragma: no cover - defensive path
                    try:
                        self._write_ndjson_event(
                            {"type": "error", "error": f"Phase 3 chat failed: {exc}", "status": 500}
                        )
                    except (BrokenPipeError, ConnectionResetError, SocketTimeout):
                        return
                return

            if parsed.path != "/v3/chat":
                self._send_json(404, {"error": "Not found"})
                return

            try:
                payload = self._read_json_body()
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
                    "toolTrace": [serialize_tool_trace_event(event) for event in response.tool_trace],
                    "sources": response.sources,
                    "usedModel": response.used_model,
                    "mode": response.mode,
                    "history": [serialize_turn(turn) for turn in history],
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
