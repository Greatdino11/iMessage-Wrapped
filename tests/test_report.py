"""Check the report against small fake databases whose answers are known. No real messages are involved."""
import sqlite3
import sys
import threading
import unittest
from contextlib import closing
from datetime import datetime, timedelta
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1] / "backend"))

import app
import demo
from analytics import APPLE_EPOCH, analyze
from contacts import ContactLookup
from imessage import extract_messages, read_only_connection
from report import build_report, report_from_analysis

FRIEND = "+12175550101"


class FakeMessages(unittest.TestCase):
    """A Messages database with one friend, one group chat and nothing in it yet."""

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "chat.db"
        self.db = sqlite3.connect(self.path)
        self.addCleanup(self.db.close)
        self.db.executescript(f"""
            CREATE TABLE handle (ROWID INTEGER PRIMARY KEY, id TEXT);
            CREATE TABLE chat (ROWID INTEGER PRIMARY KEY, chat_identifier TEXT, style INTEGER);
            CREATE TABLE message (ROWID INTEGER PRIMARY KEY, text TEXT, handle_id INTEGER, service TEXT, date INTEGER, is_from_me INTEGER);
            CREATE TABLE chat_message_join (chat_id INTEGER, message_id INTEGER);
            INSERT INTO handle VALUES (1, '{FRIEND}');
            INSERT INTO chat VALUES (1, '{FRIEND}', 45), (2, 'chat1', 43);
        """)

    def add(self, time, mine, text="hi", chat=1, service="iMessage"):
        date = int((datetime.fromisoformat(time).timestamp() - APPLE_EPOCH) * 1e9)
        row = self.db.execute("INSERT INTO message (text, handle_id, service, date, is_from_me) VALUES (?, ?, ?, ?, ?)",
                              (text, 0 if mine else 1, service, date, mine))
        self.db.execute("INSERT INTO chat_message_join VALUES (?, ?)", (chat, row.lastrowid))
        self.db.commit()

    def friend(self):
        [person] = analyze(extract_messages(self.path))["people"]
        return person

    def test_who_starts_and_how_fast_each_side_replies(self):
        self.add("2026-03-01 20:00", True)       # I start, they take 10 minutes, I take 2
        self.add("2026-03-01 20:10", False)
        self.add("2026-03-01 20:12", True)
        self.add("2026-03-02 09:00", False)      # more than 8 quiet hours later: they start
        friend = self.friend()
        self.assertEqual(friend["session_count"], 2)
        self.assertEqual(friend["initiation_ratio"], .5)
        self.assertEqual(friend["sent_ratio"], .5)
        self.assertEqual(friend["your_reply_minutes"], 2)
        self.assertEqual(friend["longest_session_messages"], 3)

    def test_group_chats_do_not_count_against_a_friend(self):
        self.add("2026-03-01 20:00", True)
        self.add("2026-03-01 20:05", False)
        for minute in range(30):
            self.add(f"2026-03-01 21:{minute:02d}", False, chat=2)
        friend = self.friend()
        self.assertEqual(friend["total_messages"], 2)
        self.assertEqual(friend["balance_score"], 100)

    def test_late_night_uses_the_clock_on_this_mac(self):
        self.add("2026-03-01 20:00", True)
        self.add("2026-03-02 00:30", False)
        self.add("2026-03-02 04:59", True)
        self.add("2026-03-02 05:00", False)
        self.assertEqual(self.friend()["late_night_messages"], 2)

    def test_months_use_the_clock_on_this_mac(self):
        self.add("2026-03-01 00:10", True)
        self.add("2026-03-31 23:50", True)
        self.assertEqual(self.friend()["monthly_counts"], [("Mar ’26", 2)])

    def test_facetime_is_ignored(self):
        self.add("2026-03-01 20:00", True)
        self.add("2026-03-01 20:01", False, service="FaceTime")
        self.assertEqual(self.friend()["total_messages"], 1)

    def test_the_database_cannot_be_changed(self):
        self.add("2026-03-01 20:00", True)
        before = self.path.read_bytes()
        with closing(read_only_connection(self.path)) as connection:
            with self.assertRaisesRegex(sqlite3.OperationalError, "readonly"):
                connection.execute("DELETE FROM message")
        self.friend()
        self.assertEqual(self.path.read_bytes(), before)

    def test_a_missing_database_gives_a_clear_error(self):
        with self.assertRaises(RuntimeError):
            extract_messages(self.path.with_name("nothing.db"))


class Report(unittest.TestCase):
    def analysis(self, *people):
        start = datetime(2026, 1, 1).timestamp()
        messages = [demo_message(number, start + 600 * i, i % 2 == 0)
                    for number, (_, count) in enumerate(people) for i in range(count)]
        names = {f"#{number}": name for number, (name, _) in enumerate(people) if name}
        return analyze(messages, lambda handle: names.get(handle, handle))

    def names(self, *people, **options):
        return [person["name"] for person in report_from_analysis(self.analysis(*people), **options)["people"]]

    def test_only_saved_contacts_with_enough_messages_and_only_first_names(self):
        self.assertEqual(self.names(("Alex Rivera", 500), ("Sam Okafor", 399), (None, 900)), ["Alex"])

    def test_people_can_be_left_out_by_name(self):
        self.assertEqual(self.names(("Alex Rivera", 500), ("Sam Okafor", 600), exclude=["sam"]), ["Alex"])

    def test_same_first_name_is_combined(self):
        report = report_from_analysis(self.analysis(("Alex Rivera", 500), ("Alex (work)", 600)))
        self.assertEqual([person["messages"] for person in report["people"]], ["1,100"])

    def test_nobody_to_report_on(self):
        with self.assertRaisesRegex(RuntimeError, "400 messages"):
            report_from_analysis(self.analysis(("Alex Rivera", 10)))


def demo_message(number, time, mine):
    from analytics import Message
    return Message(chat_id=str(number), participant=f"#{number}", timestamp=time, is_from_me=mine, text="hi")


class Contacts(unittest.TestCase):
    def test_numbers_match_however_they_are_written(self):
        lookup = ContactLookup(phones={"2175550101": "Alex"}, emails={"alex@example.com": "Alex"})
        for handle in (FRIEND, "(217) 555-0101", "217.555.0101", "Alex@Example.com"):
            self.assertEqual(lookup.name_for(handle), "Alex", handle)
        self.assertEqual(lookup.name_for("+12175550199"), "+12175550199")


class Demo(unittest.TestCase):
    """Each invented friend was given a personality. The report has to find it in their messages."""

    @classmethod
    def setUpClass(cls):
        cls.report = demo.demo_report()
        cls.people = {person["name"]: person for person in cls.report["people"]}
        cls.awards = {award["eyebrow"]: award["title"] for award in cls.report["awards"]}

    def test_finds_who_everyone_is(self):
        self.assertEqual(self.report["spotlight"]["name"], "Maya")
        self.assertEqual(self.awards["Your Day One"], "Sam")
        self.assertEqual(self.awards["The Conversation Starter"], "Priya")
        self.assertEqual(self.awards["The Balanced Friendship"], "Alex")
        self.assertEqual(self.awards["The Paragraph Writer"], "Jordan")
        self.assertEqual(max(self.people, key=lambda name: self.people[name]["reply_minutes"]), "Jordan")

    def test_measures_what_was_put_in(self):
        for friend in demo.FRIENDS:
            person = self.people[friend.name.split()[0]]
            self.assertAlmostEqual(person["balance"], 100 - abs(50 - 100 * friend.from_me) * 2, delta=6, msg=friend.name)
            self.assertAlmostEqual(person["initiation"], friend.i_start, delta=.08, msg=friend.name)

    def test_leaves_out_everyone_else(self):
        self.assertEqual(set(self.people), {friend.name.split()[0] for friend in demo.FRIENDS})

    def test_is_the_same_every_time(self):
        with TemporaryDirectory() as folder:
            again = build_report(*demo.write_databases(Path(folder)))
        self.assertEqual(again | {"mode": "demo"}, self.report)

    def test_uses_only_phone_numbers_set_aside_for_fiction(self):
        for phone in [friend.phone for friend in [*demo.FRIENDS, demo.RARELY]] + demo.UNSAVED:
            self.assertRegex(demo._digits(phone), r"^21755501\d\d$")


class LocalOnly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def status(self, method, path, host):
        with closing(HTTPConnection("127.0.0.1", self.server.server_port)) as connection:
            connection.request(method, path, headers={"Host": host})
            return connection.getresponse().status

    def test_answers_this_mac(self):
        for host in ("localhost:5173", "127.0.0.1:8000"):
            self.assertEqual(self.status("GET", "/api/report", host), 200)

    def test_refuses_other_host_names(self):
        with patch.object(app, "build_report") as build:
            for method, path in (("GET", "/api/report"), ("GET", "/api/source"), ("POST", "/api/import"), ("DELETE", "/api/data")):
                self.assertEqual(self.status(method, path, "example.com:8000"), 403)
            build.assert_not_called()


if __name__ == "__main__":
    unittest.main()
