"""Deterministic reply-draft service with mandatory human review."""

from __future__ import annotations

from typing import Any


def _select_request_sentence(reply_intent: str) -> str:
    """Choose a transparent template without inventing personal facts."""
    intent_lower = reply_intent.lower()

    if "extension" in intent_lower:
        return (
            "I would like to ask whether an extension may be possible "
            "for [Module Code]."
        )

    if (
        "clarif" in intent_lower
        or "question" in intent_lower
    ):
        return (
            "I would like to request clarification about "
            "[Specific Detail] for [Module Code]."
        )

    if (
        "tutorial" in intent_lower
        or "schedule" in intent_lower
        or "time" in intent_lower
    ):
        return (
            "I would like to ask whether an alternative tutorial "
            "or meeting time may be available for [Module Code]."
        )

    if (
        "attend" in intent_lower
        or "register" in intent_lower
    ):
        return (
            "I would like to confirm whether I may attend or register "
            "for the described activity."
        )

    return (
        "I would like to ask for guidance regarding "
        "[Specific Detail] for [Module Code]."
    )


def generate_reply(
    email_text: str,
    reply_intent: str,
) -> dict[str, Any]:
    """Generate a safe editable draft and an explicit review checklist."""
    del email_text

    request_sentence = _select_request_sentence(
        reply_intent
    )

    draft_reply = "\n".join(
        [
            "Dear Module Team,",
            "",
            request_sentence,
            (
                "Could you please advise me on the appropriate "
                "next step?"
            ),
            "",
            "Best regards,",
            "[Student Name]",
        ]
    )

    review_checklist = [
        (
            "Verify the draft against the original email before "
            "using it."
        ),
        (
            "Replace placeholders such as [Student Name], "
            "[Module Code], and [Specific Detail]."
        ),
        (
            "Confirm that the tone and requested action are "
            "appropriate."
        ),
        (
            "Copy, edit, and send the final message manually "
            "outside this prototype."
        ),
    ]

    return {
        "draft_reply": draft_reply,
        "review_checklist": review_checklist,
    }
