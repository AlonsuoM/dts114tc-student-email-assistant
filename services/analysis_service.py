"""Deterministic email-analysis service for simulated university-style emails."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


APP_DIR = Path(__file__).resolve().parents[1]
EVENTS_PATH = APP_DIR / "data" / "sample_events.json"

DATE_PATTERN = re.compile(
    r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
    r"\s+\d{1,2}\s+"
    r"(?:January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\b",
    re.IGNORECASE,
)

TIME_PATTERN = re.compile(
    r"\b(?:[01]?\d|2[0-3]):[0-5]\d\b"
    r"|\b\d{1,2}\s?(?:am|pm)\b",
    re.IGNORECASE,
)

ROOM_CHANGE_PATTERN = re.compile(
    r"\bmoved\s+to\s+(Room\s+[A-Za-z0-9-]+)",
    re.IGNORECASE,
)

SUBJECT_PATTERN = re.compile(
    r"^Subject:\s*(.+)$",
    re.IGNORECASE | re.MULTILINE,
)

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def _normalise_space(text: str) -> str:
    """Collapse whitespace while preserving a readable deterministic form."""
    return re.sub(r"\s+", " ", text).strip()


def _tokenise(text: str) -> set[str]:
    """Return normalised lowercase tokens for deterministic keyword matching."""
    return set(TOKEN_PATTERN.findall(text.lower()))


def _snippet(text: str, start: int, end: int, radius: int = 85) -> str:
    """Return a compact evidence snippet around a matched cue."""
    compact = _normalise_space(text)
    compact_lower = compact.lower()

    matched_text = _normalise_space(text[start:end])
    matched_index = compact_lower.find(matched_text.lower())

    if matched_index < 0:
        return compact[: min(len(compact), 180)]

    snippet_start = max(0, matched_index - radius)
    snippet_end = min(
        len(compact),
        matched_index + len(matched_text) + radius,
    )

    return compact[snippet_start:snippet_end].strip()


def _first_match_value(pattern: re.Pattern[str], text: str) -> str | None:
    """Return the first matching string, or None when no match exists."""
    match = pattern.search(text)

    if match is None:
        return None

    return match.group(0)


def load_events() -> list[dict[str, Any]]:
    """Load the bundled five-event local catalogue."""
    return json.loads(
        EVENTS_PATH.read_text(encoding="utf-8")
    )


def build_summary(
    email_text: str,
    action_items: list[dict[str, Any]],
) -> list[str]:
    """Produce a concise deterministic summary array."""
    subject_match = SUBJECT_PATTERN.search(email_text)

    body_without_subject = SUBJECT_PATTERN.sub(
        "",
        email_text,
        count=1,
    )

    body_without_subject = _normalise_space(body_without_subject)

    sentences = [
        sentence.strip()
        for sentence in re.split(
            r"(?<=[.!?])\s+",
            body_without_subject,
        )
        if sentence.strip()
    ]

    summary: list[str] = []

    if subject_match:
        summary.append(
            "Subject: "
            + _normalise_space(subject_match.group(1))
        )

    if sentences:
        summary.append(sentences[0])

    if action_items:
        summary.append(
            f"{len(action_items)} action item(s) identified."
        )

    if not summary:
        summary.append(
            "The pasted email contains no readable summary content."
        )

    return summary[:3]


def extract_action_items(email_text: str) -> list[dict[str, Any]]:
    """Extract transparent action items using deterministic rules."""
    action_items: list[dict[str, Any]] = []
    lower_text = email_text.lower()

    due_date = _first_match_value(DATE_PATTERN, email_text)
    due_time = _first_match_value(TIME_PATTERN, email_text)

    submission_match = re.search(
        r"\b(submit|submission|deadline)\b",
        email_text,
        re.IGNORECASE,
    )

    if submission_match:
        action_items.append(
            {
                "action": (
                    "Submit the coursework before the stated deadline."
                ),
                "due_date": due_date,
                "due_time": due_time,
                "location": None,
                "evidence_snippet": _snippet(
                    email_text,
                    submission_match.start(),
                    submission_match.end(),
                ),
            }
        )

    room_change_match = ROOM_CHANGE_PATTERN.search(email_text)

    if room_change_match:
        updated_room = room_change_match.group(1)

        action_items.append(
            {
                "action": (
                    f"Attend the tutorial in {updated_room}."
                ),
                "due_date": due_date,
                "due_time": due_time,
                "location": updated_room,
                "evidence_snippet": _snippet(
                    email_text,
                    room_change_match.start(),
                    room_change_match.end(),
                ),
            }
        )

    registration_match = re.search(
        r"\b(register|registration)\b",
        email_text,
        re.IGNORECASE,
    )

    if registration_match:
        action_items.append(
            {
                "action": (
                    "Register if you plan to attend the activity."
                ),
                "due_date": due_date,
                "due_time": due_time,
                "location": None,
                "evidence_snippet": _snippet(
                    email_text,
                    registration_match.start(),
                    registration_match.end(),
                ),
            }
        )

    attendance_match = re.search(
        r"\b(attend|attendance)\b",
        email_text,
        re.IGNORECASE,
    )

    if (
        attendance_match
        and registration_match is None
        and room_change_match is None
    ):
        action_items.append(
            {
                "action": (
                    "Attend the described activity if it is relevant."
                ),
                "due_date": due_date,
                "due_time": due_time,
                "location": None,
                "evidence_snippet": _snippet(
                    email_text,
                    attendance_match.start(),
                    attendance_match.end(),
                ),
            }
        )

    completion_match = re.search(
        r"\bcomplete\b",
        email_text,
        re.IGNORECASE,
    )

    if completion_match:
        action_items.append(
            {
                "action": (
                    "Complete the requested preparation step."
                ),
                "due_date": due_date,
                "due_time": due_time,
                "location": None,
                "evidence_snippet": _snippet(
                    email_text,
                    completion_match.start(),
                    completion_match.end(),
                ),
            }
        )

    unique_items: list[dict[str, Any]] = []
    seen_actions: set[str] = set()

    for item in action_items:
        if item["action"] not in seen_actions:
            unique_items.append(item)
            seen_actions.add(item["action"])

    return unique_items


def recommend_events(email_text: str) -> list[dict[str, Any]]:
    """Recommend relevant local events using transparent keyword overlap."""
    email_tokens = _tokenise(email_text)
    scored_events: list[tuple[int, str, dict[str, Any], list[str]]] = []

    for event in load_events():
        event_tags = {
            str(tag).lower()
            for tag in event["tags"]
        }

        matched_terms = sorted(
            email_tokens.intersection(event_tags)
        )

        if matched_terms:
            scored_events.append(
                (
                    -len(matched_terms),
                    str(event["id"]),
                    event,
                    matched_terms,
                )
            )

    scored_events.sort(
        key=lambda row: (
            row[0],
            row[1],
        )
    )

    recommendations: list[dict[str, Any]] = []

    for _, _, event, matched_terms in scored_events[:3]:
        recommendations.append(
            {
                "title": event["title"],
                "datetime": event["datetime"],
                "location": event["location"],
                "tags": event["tags"],
                "match_reason": (
                    "Matched terms: "
                    + ", ".join(matched_terms)
                ),
            }
        )

    return recommendations


def analyse_email(email_text: str) -> dict[str, Any]:
    """Return the approved API response for one email text input."""
    action_items = extract_action_items(email_text)

    return {
        "summary": build_summary(
            email_text,
            action_items,
        ),
        "action_items": action_items,
        "recommended_events": recommend_events(
            email_text
        ),
    }
