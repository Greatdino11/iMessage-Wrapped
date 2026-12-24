"""Invented friends for the demo.

Their messages are written into a small copy of Apple's Messages and Contacts databases, and the app's own code reads
them back. So the demo shows what the app really calculates, and nothing in it comes from a real conversation.

    python3 backend/demo.py demo-report.json     saves the report for the online demo
"""
from __future__ import annotations

import json
import random
import sqlite3
import sys
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import lru_cache
from math import log
from pathlib import Path
from tempfile import TemporaryDirectory

from analytics import APPLE_EPOCH
from report import build_report

END = datetime(2026, 11, 30)


@dataclass(frozen=True)
class Friend:
    name: str
    phone: str                              # 555-01xx numbers are set aside for fiction
    since: datetime
    chats_a_week: tuple[float, ...]         # spread evenly from the first day to the last
    length: float                           # messages in a typical conversation
    from_me: float                          # share of the messages
    i_start: float                          # share of the conversations
    my_reply: float                         # minutes
    their_reply: float
    hour: float                             # when they usually talk
    characters: int                         # in a typical message


FRIENDS = [
    Friend("Maya Lindqvist", "+12175550114", datetime(2023, 8, 21), (1.4, 2.8, 3.6, 5.4, 6.0, 4.4, 6.9), 13, .52, .47, 3, 4, 19.2, 34),
    Friend("Sam Okafor", "(217) 555-0127", datetime(2022, 1, 9), (3.6, 3.2, 2.1, 1.3, .9, 1.6, 2.7), 13, .57, .66, 6, 19, 18, 41),
    Friend("Alex Rivera", "217-555-0132", datetime(2022, 5, 3), (2.2, 2.0, 2.4, 2.1, 2.3, 2.2, 2.4), 11, .50, .51, 9, 9, 19, 47),
    Friend("Priya Raman", "+1 217 555 0145", datetime(2024, 1, 16), (.6, 3.4, 1.2, 4.1, 1.0, 3.9), 9, .44, .28, 5, 2, 23.2, 29),
    Friend("Leo Martin", "+12175550158", datetime(2022, 9, 2), (1.9, 1.4, .8, .5, .7, 1.5), 8, .62, .74, 7, 64, 20, 26),
    Friend("Jordan Blake", "2175550163", datetime(2022, 2, 14), (.8, .7, .8, .7, .8, .8, .7), 6, .46, .42, 38, 45, 16, 138),
    Friend("Nina Costa", "+12175550171", datetime(2025, 8, 25), (.9, 2.1, 1.7), 10, .48, .55, 4, 6, 14, 38),
]
# These must not reach the report: a barely used contact, numbers that aren't in Contacts, and a group chat.
RARELY = Friend("Theo Park", "+12175550186", datetime(2024, 3, 1), (.15, .1), 5, .5, .5, 20, 20, 15, 30)
UNSAVED = [f"+1217555{number:04d}" for number in range(190, 199)]
GROUP_POSTS_A_WEEK = 25


def _conversation(rng: random.Random, friend: Friend, time: datetime):
    """One stretch of back and forth, as (time, is it from me, text)."""
    mine = rng.random() < friend.i_start
    for _ in range(max(1, round(rng.lognormvariate(log(friend.length) - .32, .8)))):
        size = max(2, round(rng.lognormvariate(log(friend.characters) - .18, .6)))
        yield time, mine, ("blah " * size)[:size - 1] + "."
        changes = rng.random() < 1.2 * (1 - friend.from_me if mine else friend.from_me)
        if changes:
            reply = friend.their_reply if mine else friend.my_reply
            time += timedelta(minutes=min(300, rng.lognormvariate(log(reply), 1)))
            mine = not mine
        else:
            time += timedelta(minutes=rng.uniform(.1, .8))


def _chat(rng: random.Random, friend: Friend):
    days = (END - friend.since).days
    for day in range(days):
        position = day / days * (len(friend.chats_a_week) - 1)
        i = int(position)
        a_week = friend.chats_a_week[i] + (position - i) * (friend.chats_a_week[i + 1] - friend.chats_a_week[i])
        if rng.random() < a_week / 7:
            yield from _conversation(rng, friend, friend.since + timedelta(days=day, hours=rng.gauss(friend.hour, 2.2)))


def write_databases(folder: Path, seed: int = 4) -> tuple[Path, Path]:
    """Create the fake databases and return the paths the app would normally find under ~/Library."""
    rng = random.Random(seed)
    chat_db, address_book = folder / "chat.db", folder / "AddressBook"
    address_book.mkdir()
    with closing(sqlite3.connect(chat_db)) as db, db:
        db.executescript("""
            CREATE TABLE handle (ROWID INTEGER PRIMARY KEY, id TEXT);
            CREATE TABLE chat (ROWID INTEGER PRIMARY KEY, chat_identifier TEXT, style INTEGER);
            CREATE TABLE message (ROWID INTEGER PRIMARY KEY, text TEXT, handle_id INTEGER, service TEXT, date INTEGER, is_from_me INTEGER);
            CREATE TABLE chat_message_join (chat_id INTEGER, message_id INTEGER);
        """)

        def add(chat: int, handle: int, time: datetime, mine: bool, text: str) -> None:
            date = int((time.timestamp() - APPLE_EPOCH) * 1_000_000_000)
            row = db.execute("INSERT INTO message (text, handle_id, service, date, is_from_me) VALUES (?, ?, 'iMessage', ?, ?)",
                             (text, 0 if mine else handle, date, mine))
            db.execute("INSERT INTO chat_message_join VALUES (?, ?)", (chat, row.lastrowid))

        people = [*FRIENDS, RARELY]
        for number, friend in enumerate(people, 1):
            db.execute("INSERT INTO handle VALUES (?, ?)", (number, "+1" + _digits(friend.phone)))
            db.execute("INSERT INTO chat VALUES (?, ?, 45)", (number, "+1" + _digits(friend.phone)))
            for time, mine, text in _chat(rng, friend):
                add(number, number, time, mine, text)
        for number, phone in enumerate(UNSAVED, len(people) + 1):
            db.execute("INSERT INTO handle VALUES (?, ?)", (number, phone))
            db.execute("INSERT INTO chat VALUES (?, ?, 45)", (number, phone))
            for _ in range(rng.randint(2, 40)):
                add(number, number, END - timedelta(minutes=rng.uniform(0, 1_500_000)), False, "Your code is 000000.")
        group = len(people) + len(UNSAVED) + 1
        db.execute("INSERT INTO chat VALUES (?, 'chat100000000000000001', 43)", (group,))
        for _ in range(GROUP_POSTS_A_WEEK * 100):
            member = rng.randint(0, 4)      # 0 is me
            add(group, member, END - timedelta(minutes=rng.uniform(0, 100 * 7 * 1440)), member == 0, "blah")
    with closing(sqlite3.connect(address_book / "AddressBook-v22.abcddb")) as db, db:
        db.executescript("""
            CREATE TABLE ZABCDRECORD (Z_PK INTEGER PRIMARY KEY, ZFIRSTNAME TEXT, ZLASTNAME TEXT, ZORGANIZATION TEXT);
            CREATE TABLE ZABCDPHONENUMBER (ZOWNER INTEGER, ZFULLNUMBER TEXT);
        """)
        for number, friend in enumerate(people, 1):
            db.execute("INSERT INTO ZABCDRECORD VALUES (?, ?, ?, NULL)", (number, *friend.name.split()))
            db.execute("INSERT INTO ZABCDPHONENUMBER VALUES (?, ?)", (number, friend.phone))
    return chat_db, address_book


def _digits(phone: str) -> str:
    return "".join(character for character in phone if character.isdigit())[-10:]


@lru_cache
def demo_report() -> dict:
    with TemporaryDirectory() as folder:
        return build_report(*write_databases(Path(folder))) | {"mode": "demo"}


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(demo_report(), ensure_ascii=False))
