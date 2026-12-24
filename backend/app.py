"""Local HTTP API for Friendship, Wrapped. Uses only the Python standard library."""
from __future__ import annotations

import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from demo import demo_report
from imessage import DEFAULT_CHAT_DB, schema_for
from report import build_report

LOCAL_HOSTS = {"localhost", "127.0.0.1"}


class Handler(BaseHTTPRequestHandler):
    exclude: list[str] = []

    def _is_local(self) -> bool:
        """Refuse requests addressed to any other host name, so a website can't point its own name at this Mac."""
        if self.headers.get("Host", "").rsplit(":", 1)[0] in LOCAL_HOSTS:
            return True
        self._send({"error": "This service only answers this Mac."}, HTTPStatus.FORBIDDEN)
        return False

    def _send(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "http://localhost:5173")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if not self._is_local():
            return
        if self.path == "/api/source":
            self._send(schema_for(DEFAULT_CHAT_DB))
        elif self.path == "/api/report":
            self._send(demo_report())
        else:
            self._send({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if not self._is_local():
            return
        if self.path != "/api/import":
            self._send({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return
        try:
            self._send({"report": build_report(exclude=self.exclude), "mode": "live"})
        except RuntimeError as exc:
            self._send({"error": str(exc)}, HTTPStatus.FORBIDDEN)

    def do_DELETE(self) -> None:
        if not self._is_local():
            return
        if self.path == "/api/data":
            # The MVP never writes imported messages to disk; acknowledge the explicit clear action.
            self._send({"cleared": True, "detail": "No imported Messages data is persisted by this MVP."})
        else:
            self._send({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def log_message(self, format: str, *args) -> None:
        return


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exclude", metavar="NAME", nargs="+", default=[], help="first names to leave out of the report")
    Handler.exclude = parser.parse_args().exclude
    print("Friendship, Wrapped API → http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
