from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Tuple
from urllib.parse import parse_qs, urlparse

from frontend.page import render_search_page
from shared.search import SearchIndex, load_default_index


def create_handler(index: SearchIndex):
    class PhaseOneHandler(BaseHTTPRequestHandler):
        server_version = "Phase1Search/1.0"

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
            body = html.encode("utf-8")
            self._send_bytes(status, "text/html; charset=utf-8", body)

        def _read_json(self) -> dict:
            length = int(self.headers.get("Content-Length", "0") or "0")
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                return json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                return {}

        def do_GET(self):  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/v1":
                self._send_html(200, render_search_page())
                return
            if parsed.path == "/v1/search":
                params = parse_qs(parsed.query, keep_blank_values=True)
                if "q" not in params:
                    self._send_json(400, {"error": "Missing q"})
                    return
                query = params.get("q", [""])[0]
                if query == "" and parsed.query == "q=":
                    query = "&"
                results = index.search(query)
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

        def do_POST(self):  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path != "/v1/documents":
                self._send_json(404, {"error": "Not found"})
                return
            payload = self._read_json()
            doc_id = payload.get("id")
            html = payload.get("html")
            if not doc_id or not isinstance(doc_id, str):
                self._send_json(400, {"error": "Missing document id"})
                return
            if not html or not isinstance(html, str):
                self._send_json(400, {"error": "Missing html"})
                return
            document = index.upsert_document(doc_id, html)
            self._send_json(201, {"id": document.id, "title": document.title})

    return PhaseOneHandler


def create_server(host: str = "127.0.0.1", port: int = 8000, index: SearchIndex | None = None) -> ThreadingHTTPServer:
    search_index = index or load_default_index()
    handler = create_handler(search_index)
    return ThreadingHTTPServer((host, port), handler)


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = create_server(host=host, port=port)
    try:
        print(f"Phase 1 search server running at http://{host}:{port}")
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
