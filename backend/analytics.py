"""Deterministic, local-only friendship metrics.

This module deliberately reports communication patterns, not emotional intent.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from math import log1p
from statistics import mean
from typing import Callable, Iterable

APPLE_EPOCH = 978307200  # seconds from Unix epoch to 2001-01-01 UTC


@dataclass(frozen=True)
class Message:
    chat_id: str
    participant: str
    timestamp: float  # Unix seconds
    is_from_me: bool
    text: str | None = None
    service: str | None = None


def apple_nanoseconds_to_unix(value: int | float | None) -> float | None:
    if value is None:
        return None
    return APPLE_EPOCH + (float(value) / 1_000_000_000)


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    values = sorted(values)
    midpoint = len(values) // 2
    return values[midpoint] if len(values) % 2 else (values[midpoint - 1] + values[midpoint]) / 2


def analyze(messages: Iterable[Message], display_name: Callable[[str], str] | None = None) -> dict:
    """Return a UI-ready report. A new session begins after 8 idle hours."""
    rows = sorted(messages, key=lambda message: message.timestamp)
    display_name = display_name or (lambda handle: handle)
    by_person: dict[str, list[Message]] = defaultdict(list)
    for row in rows:
        if row.participant:
            by_person[row.participant].append(row)

    people = []
    for person, thread in by_person.items():
        mine = [m for m in thread if m.is_from_me]
        theirs = [m for m in thread if not m.is_from_me]
        sessions: list[list[Message]] = []
        for message in thread:
            if not sessions or message.timestamp - sessions[-1][-1].timestamp > 8 * 3600:
                sessions.append([message])
            else:
                sessions[-1].append(message)
        starts_mine = sum(1 for session in sessions if session and session[0].is_from_me)
        late_night_messages = sum(
            1 for message in thread
            if datetime.fromtimestamp(message.timestamp, tz=timezone.utc).hour < 5
        )
        text_lengths = [len(message.text.strip()) for message in thread if message.text and message.text.strip()]
        reply_times = [
            current.timestamp - previous.timestamp
            for previous, current in zip(thread, thread[1:])
            if previous.is_from_me != current.is_from_me and 0 < current.timestamp - previous.timestamp < 7 * 86400
        ]
        my_reply_times = [
            current.timestamp - previous.timestamp for previous, current in zip(thread, thread[1:])
            if current.is_from_me and not previous.is_from_me and 0 < current.timestamp - previous.timestamp < 7 * 86400
        ]
        their_reply_times = [
            current.timestamp - previous.timestamp for previous, current in zip(thread, thread[1:])
            if not current.is_from_me and previous.is_from_me and 0 < current.timestamp - previous.timestamp < 7 * 86400
        ]
        unanswered = sum(1 for i, message in enumerate(thread) if message.is_from_me and (i == len(thread) - 1 or thread[i + 1].is_from_me))
        total = len(thread)
        balance = 100 - abs(50 - (100 * len(mine) / total)) * 2 if total else 0
        initiative_balance = 100 - abs(50 - (100 * starts_mine / len(sessions))) * 2 if sessions else 0
        exchange_score = min(100, (mean(len(session) for session in sessions) / 15) * 100) if sessions else 0
        follow_through_score = max(0, 100 * (1 - unanswered / max(1, len(mine))))
        pattern_score = round(balance * .35 + initiative_balance * .25 + exchange_score * .25 + follow_through_score * .15)
        person_monthly: dict[str, int] = defaultdict(int)
        person_yearly: dict[str, int] = defaultdict(int)
        for message in thread:
            person_monthly[datetime.fromtimestamp(message.timestamp, tz=timezone.utc).strftime("%b ’%y")] += 1
            person_yearly[datetime.fromtimestamp(message.timestamp, tz=timezone.utc).strftime("%Y")] += 1
        resolved_name = display_name(person)
        first_datetime = datetime.fromtimestamp(thread[0].timestamp, tz=timezone.utc)
        last_datetime = datetime.fromtimestamp(thread[-1].timestamp, tz=timezone.utc)
        relationship_months = (last_datetime.year - first_datetime.year) * 12 + last_datetime.month - first_datetime.month + 1
        people.append({
            "name": resolved_name,
            "handle": person,
            "has_saved_name": resolved_name != person,
            "total_messages": total,
            "sent_ratio": round(len(mine) / total, 3) if total else 0,
            "balance_score": round(balance),
            "conversation_pattern_score": pattern_score,
            "follow_through_score": round(follow_through_score),
            "initiative_balance_score": round(initiative_balance),
            "exchange_score": round(exchange_score),
            "active_months": len(person_monthly),
            "relationship_months": relationship_months,
            "initiation_ratio": round(starts_mine / len(sessions), 3) if sessions else 0,
            "session_count": len(sessions),
            "avg_exchange": round(mean(len(session) for session in sessions), 1) if sessions else 0,
            "longest_session_messages": max((len(session) for session in sessions), default=0),
            "late_night_messages": late_night_messages,
            "avg_message_length": round(mean(text_lengths), 1) if text_lengths else 0,
            "median_reply_minutes": round((_median(reply_times) or 0) / 60, 1),
            "your_reply_minutes": round((_median(my_reply_times) or 0) / 60, 1),
            "their_reply_minutes": round((_median(their_reply_times) or 0) / 60, 1),
            "unanswered_sent": unanswered,
            "first_message": first_datetime.date().isoformat(),
            "last_message": last_datetime.date().isoformat(),
            "monthly_counts": list(person_monthly.items()),
            "yearly_counts": list(person_yearly.items()),
            "timeline": list(person_monthly.items())[-10:],
        })
    largest_thread = max((person["total_messages"] for person in people), default=1)
    for person in people:
        volume_score = 100 * log1p(person["total_messages"]) / log1p(largest_thread)
        consistency_score = 100 * person["active_months"] / max(1, person["relationship_months"])
        longevity_score = min(100, 100 * person["relationship_months"] / 48)
        person["connection_score"] = round(
            person["balance_score"] * .20 + person["initiative_balance_score"] * .15 +
            person["exchange_score"] * .15 + person["follow_through_score"] * .15 +
            consistency_score * .12 + longevity_score * .12 + volume_score * .11
        )
    monthly: dict[str, int] = defaultdict(int)
    for row in rows:
        monthly[datetime.fromtimestamp(row.timestamp, tz=timezone.utc).strftime("%b ’%y")] += 1
    timeline = list(monthly.items())[-10:]
    return {
        "people": sorted(people, key=lambda person: person["total_messages"], reverse=True),
        "message_count": len(rows),
        "conversation_count": len({row.chat_id for row in rows}),
        "date_range": (
            f"{datetime.fromtimestamp(rows[0].timestamp, tz=timezone.utc).strftime('%b %Y')} — "
            f"{datetime.fromtimestamp(rows[-1].timestamp, tz=timezone.utc).strftime('%b %Y')}"
        ) if rows else "No dated messages",
        "timeline": timeline,
    }
