from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from frontend.page import render_search_page
from shared.search import FINAL_TOP_K, SemanticSearchEngine, load_default_engine


def create_handler(engine: SemanticSearchEngine):
    class PhaseTwoHandler(BaseHTTPRequestHandler):
        server_version = "Phase2SemanticSearch/1.0"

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
            if parsed.path == "/v2":
                self._send_html(200, render_search_page())
                return

            if parsed.path == "/v2/search":
                params = parse_qs(parsed.query, keep_blank_values=True)
                if "q" not in params:
                    self._send_json(400, {"error": "Missing q"})
                    return

                query = params.get("q", [""])[0]
                try:
                    results = engine.search(query, final_limit=FINAL_TOP_K)
                except ValueError as exc:
                    self._send_json(400, {"error": str(exc)})
                    return
                except RuntimeError as exc:
                    self._send_json(500, {"error": str(exc)})
                    return
                except Exception as exc:  # pragma: no cover - defensive path
                    self._send_json(500, {"error": f"Semantic search failed: {exc}"})
                    return

                self._send_json(
                    200,
                    {
                        "query": query,
                        "results": [
                            {
                                "id": result.id,
                                "title": result.title,
                                "snippet": result.snippet,
                                "score": result.score,
                            }
                            for result in results
                        ],
                    },
                )
                return

            self._send_json(404, {"error": "Not found"})

    return PhaseTwoHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8001,
    engine: SemanticSearchEngine | None = None,
) -> ThreadingHTTPServer:
    search_engine = engine or load_default_engine()
    handler = create_handler(search_engine)
    return ThreadingHTTPServer((host, port), handler)


def run_server(host: str = "127.0.0.1", port: int = 8001) -> None:
    server = create_server(host=host, port=port)
    try:
        print(f"Phase 2 semantic search server running at http://{host}:{port}/v2")
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
