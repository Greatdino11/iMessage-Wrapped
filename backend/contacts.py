"""Read display names from the local macOS Contacts store, without modifying it."""
from __future__ import annotations

import re
import sqlite3
import subprocess
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

ADDRESS_BOOK_DIRECTORY = Path.home() / "Library" / "Application Support" / "AddressBook"


def _phone_key(value: str) -> str:
    digits = "".join(re.findall(r"\d", value))
    # Comparing the national portion also bridges +1, 1, and locally formatted US numbers.
    return digits[-10:] if len(digits) >= 10 else digits


def _email_key(value: str) -> str:
    return value.strip().casefold()


@dataclass
class ContactLookup:
    phones: dict[str, str] = field(default_factory=dict)
    emails: dict[str, str] = field(default_factory=dict)
    stores_found: int = 0
    stores_read: int = 0
    store_errors: list[str] = field(default_factory=list)
    contacts_app_error: str | None = None

    def name_for(self, handle: str) -> str:
        if "@" in handle:
            return self.emails.get(_email_key(handle), handle)
        return self.phones.get(_phone_key(handle), handle)

    @classmethod
    def load(cls, directory: Path = ADDRESS_BOOK_DIRECTORY) -> "ContactLookup":
        """Best-effort lookup: missing permission must never block message analysis."""
        lookup = cls()
        try:
            # Current macOS versions place the database under Sources/<account-id>/.
            # Older versions stored it directly in AddressBook, hence recursive discovery.
            stores = list(directory.rglob("*.abcddb"))
        except OSError:
            return lookup
        lookup.stores_found = len(stores)
        for store in stores:
            try:
                lookup._read_store(store)
                lookup.stores_read += 1
            except (OSError, sqlite3.Error) as exc:
                lookup.store_errors.append(str(exc))
        # Some macOS and iCloud configurations do not expose all contact cards in the
        # SQLite store. Ask the local Contacts app only as a fallback; macOS may ask
        # the user to allow this automation on the first import.
        if not lookup.phones and not lookup.emails:
            lookup._read_from_contacts_app()
        return lookup

    def _read_from_contacts_app(self) -> None:
        script = '''
set outputRows to {}
tell application "Contacts"
    repeat with contactPerson in every person
        set contactName to name of contactPerson
        repeat with contactPhone in phones of contactPerson
            set end of outputRows to "P" & tab & (value of contactPhone) & tab & contactName
        end repeat
        repeat with contactEmail in emails of contactPerson
            set end of outputRows to "E" & tab & (value of contactEmail) & tab & contactName
        end repeat
    end repeat
end tell
set AppleScript's text item delimiters to linefeed
return outputRows as text
'''
        try:
            completed = subprocess.run(
                ["osascript", "-e", script], text=True, capture_output=True, timeout=45, check=True
            )
            for row in completed.stdout.splitlines():
                kind, value, name = (row.split("\t", 2) + ["", "", ""])[:3]
                if kind == "P" and value and name:
                    self.phones.setdefault(_phone_key(value), name)
                elif kind == "E" and value and name:
                    self.emails.setdefault(_email_key(value), name)
        except (OSError, subprocess.SubprocessError) as exc:
            self.contacts_app_error = str(exc)

    def summary_for(self, handles: list[str]) -> dict:
        unique_handles = list(dict.fromkeys(handles))
        matches = sum(1 for handle in unique_handles if self.name_for(handle) != handle)
        if matches:
            status = f"Resolved {matches} of {len(unique_handles)} unique message handles from Contacts."
        elif self.contacts_app_error:
            status = "Contacts access was not granted. Allow the macOS Contacts prompt, then import again."
        elif self.stores_found == 0:
            status = "No readable Contacts database was found. Check Full Disk Access and open Contacts once to sync it."
        else:
            status = "Contacts were read, but none of the message phone numbers or emails matched a contact card."
        return {
            "matches": matches, "handles": len(unique_handles), "stores_found": self.stores_found,
            "stores_read": self.stores_read, "status": status,
        }

    def _read_store(self, path: Path) -> None:
        uri = f"file:{quote(str(path))}?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as connection:
            connection.row_factory = sqlite3.Row
            tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            if not {"ZABCDRECORD", "ZABCDPHONENUMBER"}.issubset(tables):
                return
            columns = {
                table: {row["name"] for row in connection.execute(f"PRAGMA table_info('{table}')")}
                for table in ("ZABCDRECORD", "ZABCDPHONENUMBER", "ZABCDEMAILADDRESS") if table in tables
            }
            record_columns = columns["ZABCDRECORD"]
            phone_columns = columns["ZABCDPHONENUMBER"]
            name_sql = self._name_sql(record_columns)
            phone_field = next((field for field in ("ZFULLNUMBER", "ZNUMBER", "ZVALUE") if field in phone_columns), None)
            if phone_field and "ZOWNER" in phone_columns:
                query = f"SELECT {name_sql} AS name, p.{phone_field} AS value FROM ZABCDRECORD r JOIN ZABCDPHONENUMBER p ON p.ZOWNER = r.Z_PK"
                for row in connection.execute(query):
                    if row["name"] and row["value"]:
                        self.phones.setdefault(_phone_key(str(row["value"])), str(row["name"]))
            email_columns = columns.get("ZABCDEMAILADDRESS", set())
            email_field = next((field for field in ("ZADDRESS", "ZEMAILADDRESS", "ZVALUE") if field in email_columns), None)
            if email_field and "ZOWNER" in email_columns:
                query = f"SELECT {name_sql} AS name, e.{email_field} AS value FROM ZABCDRECORD r JOIN ZABCDEMAILADDRESS e ON e.ZOWNER = r.Z_PK"
                for row in connection.execute(query):
                    if row["name"] and row["value"]:
                        self.emails.setdefault(_email_key(str(row["value"])), str(row["name"]))

    @staticmethod
    def _name_sql(columns: set[str]) -> str:
        first = "r.ZFIRSTNAME" if "ZFIRSTNAME" in columns else "''"
        last = "r.ZLASTNAME" if "ZLASTNAME" in columns else "''"
        organization = "r.ZORGANIZATION" if "ZORGANIZATION" in columns else "''"
        if "ZCOMPOSITENAME" in columns:
            return f"COALESCE(NULLIF(r.ZCOMPOSITENAME, ''), NULLIF({organization}, ''), NULLIF(TRIM(COALESCE({first}, '') || ' ' || COALESCE({last}, '')), ''))"
        return f"COALESCE(NULLIF({organization}, ''), NULLIF(TRIM(COALESCE({first}, '') || ' ' || COALESCE({last}, '')), ''))"
