"""Local HTTP API for Friendship, Wrapped. Uses only the Python standard library."""
from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from analytics import analyze
from contacts import ContactLookup
from imessage import DEFAULT_CHAT_DB, extract_messages, schema_for
from sample_data import demo_report, report_from_analysis


class Handler(BaseHTTPRequestHandler):
    def _send(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "http://localhost:5173")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/api/source":
            self._send(schema_for(DEFAULT_CHAT_DB))
        elif self.path == "/api/report":
            self._send(demo_report())
        else:
            self._send({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if self.path != "/api/import":
            self._send({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return
        try:
            contacts = ContactLookup.load()
            messages = extract_messages(DEFAULT_CHAT_DB)
            report = report_from_analysis(analyze(messages, contacts.name_for))
            report["contact_lookup"] = contacts.summary_for([message.participant for message in messages])
            self._send({"report": report, "mode": "live"})
        except RuntimeError as exc:
            self._send({"error": str(exc)}, HTTPStatus.FORBIDDEN)

    def do_DELETE(self) -> None:
        if self.path == "/api/data":
            # The MVP never writes imported messages to disk; acknowledge the explicit clear action.
            self._send({"cleared": True, "detail": "No imported Messages data is persisted by this MVP."})
        else:
            self._send({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def log_message(self, format: str, *args) -> None:
        return


if __name__ == "__main__":
    print("Friendship, Wrapped API → http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
