"""Version-tolerant read-only adapter for macOS Messages chat.db."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

from analytics import Message, apple_nanoseconds_to_unix

DEFAULT_CHAT_DB = Path.home() / "Library" / "Messages" / "chat.db"
ONE_TO_ONE = 45  # Apple's chat.style for a chat with one person; group chats are 43


def _access_error(path: Path, error: Exception) -> RuntimeError:
    """Translate SQLite's opaque macOS permission error into an actionable message."""
    message = str(error).lower()
    if any(fragment in message for fragment in ("unable to open", "authorization denied", "permission denied", "readonly")):
        return RuntimeError(
            "macOS blocked access to ~/Library/Messages/chat.db. Grant Full Disk Access to the app "
            "that launched python3 (Terminal, iTerm, or Codex), then fully quit and reopen that app "
            "before restarting the Friendship, Wrapped API."
        )
    return RuntimeError(f"Could not read the Messages database: {error}")


def read_only_connection(path: Path) -> sqlite3.Connection:
    """Open the Apple database without any possibility of changing it."""
    path = path.expanduser()
    # `mode=ro` guarantees the original Apple database cannot be written to.
    uri = f"file:{quote(str(path))}?mode=ro"
    try:
        connection = sqlite3.connect(uri, uri=True)
    except (sqlite3.Error, OSError) as exc:
        raise _access_error(path, exc) from exc
    connection.row_factory = sqlite3.Row
    return connection


def schema_for(path: Path = DEFAULT_CHAT_DB) -> dict:
    result = {"path": str(path), "exists": path.exists(), "accessible": False, "tables": {}, "error": None}
    if not result["exists"]:
        return result
    try:
        with closing(read_only_connection(path)) as connection:
            tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            result["tables"] = {
                table: [column["name"] for column in connection.execute(f"PRAGMA table_info('{table}')")]
                for table in tables
            }
            result["accessible"] = True
    except RuntimeError as exc:
        result["error"] = str(exc)
    return result


def extract_messages(path: Path = DEFAULT_CHAT_DB) -> list[Message]:
    """Extract the stable subset of schema fields used by the MVP, from one-to-one chats.

    Group chats are left out: a friend's posts there would count as messages to you, but yours wouldn't count as
    messages to them, so anyone you share a busy group with would look one-sided.
    The availability checks keep the importer resilient to macOS schema changes.
    """
    schema = schema_for(path)
    required = {"message", "chat_message_join", "chat", "handle"}
    if not schema["accessible"]:
        raise RuntimeError(schema["error"] or "Messages database is unavailable")
    if not required.issubset(schema["tables"]):
        raise RuntimeError("This Messages database does not expose the required chat tables.")
    message_columns = set(schema["tables"]["message"])
    text = "m.text" if "text" in message_columns else "NULL"
    service = "m.service" if "service" in message_columns else "NULL"
    handle = "COALESCE(h.id, c.chat_identifier, 'Unknown')" if "handle_id" in message_columns else "COALESCE(c.chat_identifier, 'Unknown')"
    handle_join = "LEFT JOIN handle h ON h.ROWID = m.handle_id" if "handle_id" in message_columns else ""
    one_to_one = f"AND c.style = {ONE_TO_ONE}" if "style" in schema["tables"]["chat"] else ""
    query = f"""
      SELECT c.ROWID AS chat_id, {handle} AS participant, m.date, m.is_from_me, {text} AS text, {service} AS service
      FROM message m
      JOIN chat_message_join cmj ON cmj.message_id = m.ROWID
      JOIN chat c ON c.ROWID = cmj.chat_id
      {handle_join}
      WHERE m.date IS NOT NULL
        AND LOWER(COALESCE({service}, '')) NOT LIKE '%facetime%'
        AND LOWER(COALESCE(c.chat_identifier, '')) NOT LIKE '%facetime%'
        {one_to_one}
      ORDER BY m.date ASC
    """
    with closing(read_only_connection(path)) as connection:
        return [
            Message(
                chat_id=str(row["chat_id"]), participant=str(row["participant"]),
                timestamp=apple_nanoseconds_to_unix(row["date"]) or 0,
                is_from_me=bool(row["is_from_me"]), text=row["text"], service=row["service"],
            )
            for row in connection.execute(query)
        ]
