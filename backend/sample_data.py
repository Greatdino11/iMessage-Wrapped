"""Safe fictional fixture data used for the demo experience."""
from __future__ import annotations

from datetime import datetime
from math import log1p


def _first_name(person: dict) -> str:
    return person["name"].strip().split()[0]


def _combine_same_first_names(people: list[dict]) -> list[dict]:
    """Combine contact records that intentionally share one privacy-safe display name."""
    groups: dict[str, list[dict]] = {}
    for person in people:
        groups.setdefault(_first_name(person), []).append(person)
    combined = []
    for name, entries in groups.items():
        if len(entries) == 1:
            combined.append(entries[0])
            continue
        message_count = sum(entry["total_messages"] for entry in entries)
        sent_ratio = sum(entry["sent_ratio"] * entry["total_messages"] for entry in entries) / message_count
        sessions = sum(entry["session_count"] for entry in entries)
        initiation_ratio = sum(entry["initiation_ratio"] * entry["session_count"] for entry in entries) / max(1, sessions)
        average_exchange = sum(entry["avg_exchange"] * entry["session_count"] for entry in entries) / max(1, sessions)
        unanswered = sum(entry["unanswered_sent"] for entry in entries)
        balance = 100 - abs(50 - sent_ratio * 100) * 2
        initiative_balance = 100 - abs(50 - initiation_ratio * 100) * 2
        exchange_score = min(100, average_exchange / 15 * 100)
        sent_messages = max(1, round(message_count * sent_ratio))
        follow_through_score = max(0, 100 * (1 - unanswered / sent_messages))
        timeline_totals: dict[str, int] = {}
        yearly_totals: dict[str, int] = {}
        for entry in entries:
            for label, value in entry.get("monthly_counts", entry.get("timeline", [])):
                timeline_totals[label] = timeline_totals.get(label, 0) + value
            for label, value in entry.get("yearly_counts", []):
                yearly_totals[label] = yearly_totals.get(label, 0) + value
        monthly_counts = sorted(timeline_totals.items(), key=lambda item: datetime.strptime(item[0].replace("’", ""), "%b %y"))
        relationship_months = (datetime.fromisoformat(max(entry["last_message"] for entry in entries)).year - datetime.fromisoformat(min(entry["first_message"] for entry in entries)).year) * 12 + (datetime.fromisoformat(max(entry["last_message"] for entry in entries)).month - datetime.fromisoformat(min(entry["first_message"] for entry in entries)).month) + 1
        combined.append({
            **entries[0], "name": name, "total_messages": message_count, "sent_ratio": sent_ratio,
            "session_count": sessions, "initiation_ratio": initiation_ratio, "avg_exchange": average_exchange,
            "unanswered_sent": unanswered, "balance_score": round(balance),
            "longest_session_messages": max(entry["longest_session_messages"] for entry in entries),
            "late_night_messages": sum(entry["late_night_messages"] for entry in entries),
            "avg_message_length": round(sum(entry["avg_message_length"] * entry["total_messages"] for entry in entries) / message_count, 1),
            "conversation_pattern_score": round(balance * .35 + initiative_balance * .25 + exchange_score * .25 + follow_through_score * .15),
            "follow_through_score": round(follow_through_score), "initiative_balance_score": round(initiative_balance), "exchange_score": round(exchange_score),
            "active_months": len(monthly_counts), "relationship_months": relationship_months,
            "median_reply_minutes": round(sum(entry["median_reply_minutes"] * entry["total_messages"] for entry in entries) / message_count, 1),
            "your_reply_minutes": round(sum(entry["your_reply_minutes"] * entry["total_messages"] for entry in entries) / message_count, 1),
            "their_reply_minutes": round(sum(entry["their_reply_minutes"] * entry["total_messages"] for entry in entries) / message_count, 1),
            "first_message": min(entry["first_message"] for entry in entries), "last_message": max(entry["last_message"] for entry in entries),
            "monthly_counts": monthly_counts, "yearly_counts": sorted(yearly_totals.items()), "timeline": monthly_counts[-10:],
        })
    largest_thread = max((person["total_messages"] for person in combined), default=1)
    for person in combined:
        volume_score = 100 * log1p(person["total_messages"]) / log1p(largest_thread)
        consistency_score = 100 * person["active_months"] / max(1, person["relationship_months"])
        longevity_score = min(100, 100 * person["relationship_months"] / 48)
        person["connection_score"] = round(
            person["balance_score"] * .20 + person["initiative_balance_score"] * .15 + person["exchange_score"] * .15 +
            person["follow_through_score"] * .15 + consistency_score * .12 + longevity_score * .12 + volume_score * .11
        )
    return sorted(combined, key=lambda person: person["total_messages"], reverse=True)


def _fingerprint(person: dict) -> list[dict]:
    """A visual vocabulary for a friendship's communication rhythm."""
    consistency = round(100 * person["active_months"] / max(1, person["relationship_months"]))
    return [
        {"label": "Deep conversations", "value": min(100, round(person["avg_exchange"] / 15 * 100)), "detail": f"{person['avg_exchange']:.0f} messages per stretch"},
        {"label": "Shared energy", "value": person["balance_score"], "detail": f"{person['balance_score']}% message balance"},
        {"label": "Consistency", "value": consistency, "detail": f"{person['active_months']} active months"},
        {"label": "Late-night energy", "value": min(100, round(100 * person["late_night_messages"] / max(1, person["total_messages"]) * 8)), "detail": f"{person['late_night_messages']:,} messages after midnight"},
    ]


def demo_report() -> dict:
    return {
        "mode": "demo",
        "summary": {"message_count": 47293, "conversation_count": 36, "date_range": "Jan 2022 — Jul 2026", "you": "You"},
        "spotlight": {
            "name": "Alex", "avatar": "A", "relationship": "Your most balanced friendship",
            "headline": "You meet each other in the middle.",
            "body": "Over four years, your conversations with Alex have stayed remarkably mutual — in both volume and momentum.",
            "sent_ratio": 0.52, "initiation_ratio": 0.49, "reply_minutes": 18, "your_reply_minutes": 16, "their_reply_minutes": 20, "active_months": 42, "total_messages": 8942,
        },
        "timeline": [
            ["Aug ’22", 38], ["Jan ’23", 72], ["Jun ’23", 55], ["Nov ’23", 91], ["Apr ’24", 74],
            ["Sep ’24", 128], ["Feb ’25", 103], ["Jul ’25", 157], ["Dec ’25", 123], ["Jul ’26", 146]
        ],
        "cards": [
            {"eyebrow": "The balanced one", "title": "Alex", "detail": "52% you · 48% Alex", "tone": "lavender", "icon": "↔"},
            {"eyebrow": "The long-running thread", "title": "Sam", "detail": "1,248 days in conversation", "tone": "peach", "icon": "∞"},
            {"eyebrow": "The quiet constant", "title": "Jordan", "detail": "Fewer texts, steady rhythm", "tone": "mint", "icon": "◌"},
            {"eyebrow": "Most changed", "title": "Maya", "detail": "3.1× more active this year", "tone": "sky", "icon": "↗"}
        ],
        "awards": [
            {"eyebrow": "Your Day One", "title": "Sam", "detail": "In your messages since 2022", "tone": "lavender", "icon": "✦"},
            {"eyebrow": "The Conversation Starter", "title": "Alex", "detail": "They begin 51% of your conversations", "tone": "peach", "icon": "→"},
            {"eyebrow": "The Balanced Friendship", "title": "Alex", "detail": "52% you · 48% them", "tone": "mint", "icon": "↔"},
            {"eyebrow": "The Marathon", "title": "Maya", "detail": "184 messages in one stretch", "tone": "sky", "icon": "∞"},
            {"eyebrow": "The Double-Texter", "title": "Sam", "detail": "32 follow-ups from you", "tone": "peach", "icon": "••"},
            {"eyebrow": "The Paragraph Writer", "title": "Jordan", "detail": "126 characters per message", "tone": "lavender", "icon": "¶"}
        ],
        "story": "Alex is one of the rhythms you returned to most. Your messages are remarkably balanced, and your conversations keep finding their way back to each other.",
        "discovery": {"name": "Jordan", "rank": 5, "messages": 2948},
        "fingerprint": {"name": "Alex", "traits": [
            {"label": "Deep conversations", "value": 82, "detail": "12 messages per stretch"},
            {"label": "Shared energy", "value": 96, "detail": "96% message balance"},
            {"label": "Consistency", "value": 88, "detail": "42 active months"},
            {"label": "Late-night energy", "value": 58, "detail": "214 messages after midnight"}
        ]},
        "people": [
            {"name": "Alex", "initial": "A", "messages": "8,942", "balance": 96, "conversation_score": 94, "connection_score": 93, "initiation": .49, "reply_minutes": 18, "note": "even energy", "timeline": [["Oct ’25", 88], ["Nov ’25", 71]], "yearly": [["2022", 440], ["2023", 864], ["2024", 753], ["2025", 1220], ["2026", 680]]},
            {"name": "Sam", "initial": "S", "messages": "6,217", "balance": 78, "conversation_score": 82, "connection_score": 83, "initiation": .56, "reply_minutes": 25, "note": "longest history", "timeline": [["Oct ’25", 55], ["Nov ’25", 80]], "yearly": [["2022", 600], ["2023", 790], ["2024", 660], ["2025", 920], ["2026", 470]]},
            {"name": "Maya", "initial": "M", "messages": "5,416", "balance": 84, "conversation_score": 87, "connection_score": 88, "initiation": .51, "reply_minutes": 12, "note": "growing fast", "timeline": [["Oct ’25", 45], ["Nov ’25", 90]], "yearly": [["2022", 100], ["2023", 280], ["2024", 670], ["2025", 1110], ["2026", 790]]},
        ],
    }


def report_from_analysis(analysis: dict) -> dict:
    """Turn local-only metrics into the visual report contract used by the UI."""
    people = [
        person for person in analysis.get("people", [])
        if person.get("has_saved_name")
        and _first_name(person).casefold() not in {"baka", "facetime"}
        and person["total_messages"] >= 400
    ]
    people = _combine_same_first_names(people)
    if not people:
        raise RuntimeError("No saved Contacts met the report filters (at least 400 messages, excluding Baka and FaceTime).")
    top = people[0]
    def name_for(person: dict) -> str:
        # Keep full contact names local; the report only exposes a first name.
        return _first_name(person)
    labels = ["Most active conversation", "Longest-running rhythm", "Steady presence", "A changing connection"]
    tones = ["lavender", "peach", "mint", "sky"]
    icons = ["↔", "∞", "◌", "↗"]
    cards = []
    for index, person in enumerate(people[:4]):
        cards.append({
            "eyebrow": labels[index], "title": name_for(person),
            "detail": f"{person['total_messages']:,} messages · {person['session_count']} conversations",
            "tone": tones[index], "icon": icons[index],
        })
    day_one = min(people, key=lambda person: person["first_message"])
    conversation_starter = min(people, key=lambda person: person["initiation_ratio"])
    balanced = max(people, key=lambda person: person["balance_score"])
    marathon = max(people, key=lambda person: person["longest_session_messages"])
    double_texter = max(people, key=lambda person: person["unanswered_sent"])
    paragraph_writer = max(people, key=lambda person: person["avg_message_length"])
    awards = [
        {"eyebrow": "Your Day One", "title": name_for(day_one), "detail": f"In your messages since {day_one['first_message'][:4]}", "tone": "lavender", "icon": "✦"},
        {"eyebrow": "The Conversation Starter", "title": name_for(conversation_starter), "detail": f"They begin {round((1 - conversation_starter['initiation_ratio']) * 100)}% of your conversations", "tone": "peach", "icon": "→"},
        {"eyebrow": "The Balanced Friendship", "title": name_for(balanced), "detail": f"{round(balanced['sent_ratio'] * 100)}% you · {round((1 - balanced['sent_ratio']) * 100)}% them", "tone": "mint", "icon": "↔"},
        {"eyebrow": "The Marathon", "title": name_for(marathon), "detail": f"{marathon['longest_session_messages']:,} messages in one stretch", "tone": "sky", "icon": "∞"},
        {"eyebrow": "The Double-Texter", "title": name_for(double_texter), "detail": f"{double_texter['unanswered_sent']:,} follow-ups from you", "tone": "peach", "icon": "••"},
        {"eyebrow": "The Paragraph Writer", "title": name_for(paragraph_writer), "detail": f"{paragraph_writer['avg_message_length']:.0f} characters per message", "tone": "lavender", "icon": "¶"},
    ]
    surprise_index = min(4, len(people) - 1)
    surprise = people[surprise_index]
    story = (
        f"{name_for(top)} is one of the rhythms you returned to most. "
        f"Your messages are {top['balance_score']}% balanced, and your conversations stretch to "
        f"{top['avg_exchange']:.0f} messages at a time. The numbers cannot define the friendship—"
        f"but they do show a pattern you kept choosing."
    )
    return {
        "mode": "live",
        "summary": {"message_count": analysis["message_count"], "conversation_count": analysis["conversation_count"], "date_range": analysis["date_range"], "you": "You"},
        "spotlight": {
            "name": name_for(top), "avatar": name_for(top)[0].upper(), "relationship": "Your most active conversation",
            "headline": "A rhythm you return to.",
            "body": f"This conversation has {top['total_messages']:,} messages across {top['session_count']} distinct stretches of time. The numbers describe activity, not what the relationship means.",
            "sent_ratio": top["sent_ratio"], "initiation_ratio": top["initiation_ratio"], "total_messages": top["total_messages"], "your_reply_minutes": top["your_reply_minutes"], "their_reply_minutes": top["their_reply_minutes"],
            "reply_minutes": top["median_reply_minutes"], "active_months": max(1, len(analysis.get("timeline", []))),
        },
        "timeline": top.get("timeline") or analysis.get("timeline", []), "cards": cards,
        "awards": awards,
        "story": story,
        "discovery": {"name": name_for(surprise), "rank": surprise_index + 1, "messages": surprise["total_messages"]},
        "fingerprint": {"name": name_for(top), "traits": _fingerprint(top)},
        "people": [
            {
                "name": name_for(person), "initial": name_for(person)[0].upper(), "messages": f"{person['total_messages']:,}",
                "balance": person["balance_score"], "conversation_score": person["conversation_pattern_score"], "connection_score": person["connection_score"], "initiation": person["initiation_ratio"],
                "reply_minutes": person["median_reply_minutes"], "note": f"{person['avg_exchange']} messages/session",
                "timeline": person.get("timeline", []), "yearly": person.get("yearly_counts", []),
            }
            for person in people
        ],
    }
