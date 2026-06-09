
"""Automated tests for the generated Student Email Assistant Prototype."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest


APP_DIR = Path(__file__).resolve().parents[1]

if str(APP_DIR) not in sys.path:
    sys.path.insert(
        0,
        str(APP_DIR),
    )

from app import app  # noqa: E402
from services.analysis_service import analyse_email  # noqa: E402
from services.reply_service import generate_reply  # noqa: E402


DATA_DIR = APP_DIR / "data"
STATIC_DIR = APP_DIR / "static"

SAMPLE_EMAILS = json.loads(
    (DATA_DIR / "sample_emails.json").read_text(
        encoding="utf-8"
    )
)

SAMPLE_EVENTS = json.loads(
    (DATA_DIR / "sample_events.json").read_text(
        encoding="utf-8"
    )
)

EMAIL_BY_ID = {
    email["id"]: email
    for email in SAMPLE_EMAILS
}

EVENT_BY_ID = {
    event["id"]: event
    for event in SAMPLE_EVENTS
}


@pytest.fixture()
def client():
    """Return an isolated Flask test client."""
    app.config.update(
        TESTING=True
    )

    with app.test_client() as test_client:
        yield test_client


def _normalise_space(text: str) -> str:
    """Collapse whitespace for grounded-snippet comparisons."""
    return re.sub(
        r"\s+",
        " ",
        text,
    ).strip()


def _registered_application_routes() -> set[tuple[str, str]]:
    """Return GET and POST application routes, excluding Flask static."""
    routes: set[tuple[str, str]] = set()

    for rule in app.url_map.iter_rules():
        if rule.endpoint == "static":
            continue

        for method in (
            set(rule.methods)
            .intersection(
                {
                    "GET",
                    "POST",
                }
            )
        ):
            routes.add(
                (
                    method,
                    rule.rule,
                )
            )

    return routes


# ============================================================
# Route contract and dashboard tests
# ============================================================

def test_application_registers_exactly_four_frozen_routes():
    """Only the approved application routes should be exposed."""
    assert _registered_application_routes() == {
        (
            "GET",
            "/",
        ),
        (
            "GET",
            "/api/health",
        ),
        (
            "POST",
            "/api/analyse-email",
        ),
        (
            "POST",
            "/api/generate-reply",
        ),
    }


def test_dashboard_route_serves_html(client):
    """The website route should render the student-facing dashboard."""
    response = client.get(
        "/"
    )

    html = response.get_data(
        as_text=True
    )

    assert response.status_code == 200
    assert "text/html" in response.content_type
    assert "Student Email Assistant Prototype" in html
    assert 'id="analysis-form"' in html
    assert 'id="reply-form"' in html
    assert response.headers["Cache-Control"] == "no-store"


def test_dashboard_contains_safety_notice(client):
    """The dashboard should make the prototype boundary visible."""
    html = client.get(
        "/"
    ).get_data(
        as_text=True
    )

    assert "Use anonymised or simulated university-style emails only." in html
    assert "No mailbox login is required." in html
    assert "Nothing is sent automatically." in html
    assert "Manual review required before any external use." in html


def test_dashboard_contains_no_file_upload_or_send_button(client):
    """The interface must not imply mailbox integration or sending."""
    html = client.get(
        "/"
    ).get_data(
        as_text=True
    )

    assert re.search(
        r'type\s*=\s*["\']file["\']',
        html,
        flags=re.IGNORECASE,
    ) is None

    assert re.search(
        r"<button[^>]*>\s*Send(?:\s+Email)?\s*</button>",
        html,
        flags=re.IGNORECASE,
    ) is None


def test_generated_static_assets_are_served(client):
    """CSS, JavaScript, and the accepted generated image should load."""
    styles_response = client.get(
        "/static/styles.css"
    )

    javascript_response = client.get(
        "/static/app.js"
    )

    visual_response = client.get(
        "/static/generated_email_assistant_visual.png"
    )

    assert styles_response.status_code == 200
    assert ":root" in styles_response.get_data(
        as_text=True
    )

    assert javascript_response.status_code == 200
    assert '"/api/analyse-email"' in javascript_response.get_data(
        as_text=True
    )

    assert visual_response.status_code == 200
    assert len(
        visual_response.get_data()
    ) >= 10_000


def test_frontend_javascript_uses_approved_endpoints_and_safe_rendering():
    """Dynamic content should use approved routes and textContent."""
    javascript = (
        STATIC_DIR
        / "app.js"
    ).read_text(
        encoding="utf-8"
    )

    assert '"/api/analyse-email"' in javascript
    assert '"/api/generate-reply"' in javascript
    assert "element.textContent = text" in javascript
    assert "innerHTML" not in javascript


# ============================================================
# Health-check tests
# ============================================================

def test_health_route_returns_service_status(client):
    """The operational health route should expose the frozen contract."""
    response = client.get(
        "/api/health"
    )

    assert response.status_code == 200

    assert response.get_json() == {
        "status": "ok",
        "service": "student-email-assistant",
        "version": "1.0.0",
    }


def test_health_route_is_deterministic(client):
    """Repeated health requests should return byte-identical responses."""
    first_response = client.get(
        "/api/health"
    )

    second_response = client.get(
        "/api/health"
    )

    assert first_response.get_data() == second_response.get_data()


# ============================================================
# Analysis endpoint tests
# ============================================================

def test_analyse_email_returns_summary_and_action_items(client):
    """A valid deadline fixture should produce transparent results."""
    response = client.post(
        "/api/analyse-email",
        json={
            "email_text": EMAIL_BY_ID["E01"]["email_text"],
        },
    )

    payload = response.get_json()

    assert response.status_code == 200

    assert set(
        payload.keys()
    ) == {
        "summary",
        "action_items",
        "recommended_events",
    }

    assert isinstance(
        payload["summary"],
        list,
    )

    assert len(
        payload["summary"]
    ) >= 1

    assert isinstance(
        payload["action_items"],
        list,
    )

    assert len(
        payload["action_items"]
    ) >= 1


def test_analysis_response_uses_exact_approved_schema(client):
    """Analysis response objects should use the documented fields only."""
    payload = client.post(
        "/api/analyse-email",
        json={
            "email_text": EMAIL_BY_ID["E01"]["email_text"],
        },
    ).get_json()

    assert set(
        payload.keys()
    ) == {
        "summary",
        "action_items",
        "recommended_events",
    }

    for item in payload["action_items"]:
        assert set(
            item.keys()
        ) == {
            "action",
            "due_date",
            "due_time",
            "location",
            "evidence_snippet",
        }

    for event in payload["recommended_events"]:
        assert set(
            event.keys()
        ) == {
            "title",
            "datetime",
            "location",
            "tags",
            "match_reason",
        }


def test_analyse_email_is_deterministic(client):
    """Identical analysis requests should return byte-identical JSON."""
    request_body = {
        "email_text": EMAIL_BY_ID["E01"]["email_text"],
    }

    first_response = client.post(
        "/api/analyse-email",
        json=request_body,
    )

    second_response = client.post(
        "/api/analyse-email",
        json=request_body,
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert first_response.get_data() == second_response.get_data()


def test_deadline_fixture_extracts_date_and_time(client):
    """The coursework fixture should expose its deadline details."""
    payload = client.post(
        "/api/analyse-email",
        json={
            "email_text": EMAIL_BY_ID["E01"]["email_text"],
        },
    ).get_json()

    assert any(
        item["due_date"] == "Friday 19 June"
        and item["due_time"] == "17:00"
        for item in payload["action_items"]
    )


def test_room_change_fixture_extracts_updated_room(client):
    """The room-change fixture should expose the new teaching room."""
    payload = client.post(
        "/api/analyse-email",
        json={
            "email_text": EMAIL_BY_ID["E02"]["email_text"],
        },
    ).get_json()

    assert any(
        item["location"] == "Room TC-302"
        for item in payload["action_items"]
    )


def test_action_item_evidence_snippets_are_grounded_in_input(client):
    """Evidence snippets must be copied from the analysed email."""
    source_email = EMAIL_BY_ID["E01"]["email_text"]

    payload = client.post(
        "/api/analyse-email",
        json={
            "email_text": source_email,
        },
    ).get_json()

    normalised_source = _normalise_space(
        source_email
    )

    for item in payload["action_items"]:
        assert item["evidence_snippet"]
        assert item["evidence_snippet"] in normalised_source


@pytest.mark.parametrize(
    "request_kwargs",
    [
        {
            "data": "plain text",
            "content_type": "text/plain",
        },
        {
            "data": "{",
            "content_type": "application/json",
        },
        {
            "json": {},
        },
        {
            "json": {
                "email_text": "   ",
            },
        },
        {
            "json": {
                "email_text": "x" * 5001,
            },
        },
        {
            "json": {
                "email_text": "A simulated email.",
                "unexpected_field": "not allowed",
            },
        },
    ],
)
def test_analyse_email_rejects_invalid_requests(
    client,
    request_kwargs: dict[str, Any],
):
    """Malformed or out-of-contract analysis requests must return 400."""
    response = client.post(
        "/api/analyse-email",
        **request_kwargs,
    )

    payload = response.get_json()

    assert response.status_code == 400
    assert payload["error"] == "invalid_request"
    assert payload["message"]


# ============================================================
# Event-recommendation tests
# ============================================================

def test_analyse_email_returns_recommended_events(client):
    """A deadline fixture should match the academic-support event."""
    payload = client.post(
        "/api/analyse-email",
        json={
            "email_text": EMAIL_BY_ID["E01"]["email_text"],
        },
    ).get_json()

    titles = [
        event["title"]
        for event in payload["recommended_events"]
    ]

    assert "Academic Writing Workshop" in titles


def test_event_recommendation_order_is_deterministic(client):
    """Identical email text should preserve recommendation order."""
    request_body = {
        "email_text": (
            "Study stress and mindfulness support alongside "
            "AI technology, music, and social activities."
        ),
    }

    first_payload = client.post(
        "/api/analyse-email",
        json=request_body,
    ).get_json()

    second_payload = client.post(
        "/api/analyse-email",
        json=request_body,
    ).get_json()

    assert (
        first_payload["recommended_events"]
        == second_payload["recommended_events"]
    )


def test_event_recommendation_order_uses_score_then_stable_id(client):
    """Keyword overlap score and event ID should determine order."""
    payload = client.post(
        "/api/analyse-email",
        json={
            "email_text": (
                "Study stress and mindfulness support alongside "
                "AI technology, music, and social activities."
            ),
        },
    ).get_json()

    titles = [
        event["title"]
        for event in payload["recommended_events"]
    ]

    assert titles == [
        "Stress Management Workshop",
        "AI Innovation Talk",
        "Campus Music Night",
    ]


@pytest.mark.parametrize(
    "fixture",
    SAMPLE_EMAILS,
    ids=[
        email["id"]
        for email in SAMPLE_EMAILS
    ],
)
def test_curated_fixture_expected_event_matches_are_present(
    client,
    fixture: dict[str, Any],
):
    """Each curated fixture should preserve its expected recommendation."""
    payload = client.post(
        "/api/analyse-email",
        json={
            "email_text": fixture["email_text"],
        },
    ).get_json()

    returned_titles = {
        event["title"]
        for event in payload["recommended_events"]
    }

    expected_titles = {
        EVENT_BY_ID[event_id]["title"]
        for event_id in fixture["expected_event_ids"]
    }

    if expected_titles:
        assert expected_titles.issubset(
            returned_titles
        )
    else:
        assert returned_titles == set()


def test_recommended_events_include_transparent_match_reasons(client):
    """Every recommended event should explain its keyword match."""
    payload = client.post(
        "/api/analyse-email",
        json={
            "email_text": EMAIL_BY_ID["E04"]["email_text"],
        },
    ).get_json()

    assert payload["recommended_events"]

    for event in payload["recommended_events"]:
        assert event["match_reason"].startswith(
            "Matched terms: "
        )


# ============================================================
# Reply-draft tests
# ============================================================

def test_generate_reply_returns_draft_and_review_checklist(client):
    """The reply endpoint should return editable text and safeguards."""
    response = client.post(
        "/api/generate-reply",
        json={
            "email_text": EMAIL_BY_ID["E01"]["email_text"],
            "reply_intent": (
                "Ask whether an extension may be possible."
            ),
        },
    )

    payload = response.get_json()

    assert response.status_code == 200

    assert set(
        payload.keys()
    ) == {
        "draft_reply",
        "review_checklist",
    }

    assert payload["draft_reply"]
    assert payload["review_checklist"]


def test_generate_reply_uses_placeholders_for_ambiguous_details(client):
    """The generated draft must avoid inventing personal facts."""
    payload = client.post(
        "/api/generate-reply",
        json={
            "email_text": EMAIL_BY_ID["E01"]["email_text"],
            "reply_intent": (
                "Ask whether an extension may be possible."
            ),
        },
    ).get_json()

    assert "[Student Name]" in payload["draft_reply"]
    assert "[Module Code]" in payload["draft_reply"]


def test_generate_reply_checklist_requires_manual_external_use(client):
    """The checklist should retain explicit human responsibility."""
    payload = client.post(
        "/api/generate-reply",
        json={
            "email_text": EMAIL_BY_ID["E02"]["email_text"],
            "reply_intent": (
                "Ask whether another tutorial time is available."
            ),
        },
    ).get_json()

    checklist_text = " ".join(
        payload["review_checklist"]
    ).lower()

    assert "verify" in checklist_text
    assert "manually" in checklist_text
    assert "outside this prototype" in checklist_text


@pytest.mark.parametrize(
    "request_kwargs",
    [
        {
            "json": {
                "email_text": "A simulated email.",
            },
        },
        {
            "json": {
                "reply_intent": "Ask for clarification.",
            },
        },
        {
            "json": {
                "email_text": "A simulated email.",
                "reply_intent": "   ",
            },
        },
        {
            "json": {
                "email_text": "x" * 5001,
                "reply_intent": "Ask for clarification.",
            },
        },
        {
            "json": {
                "email_text": "A simulated email.",
                "reply_intent": "x" * 501,
            },
        },
        {
            "json": {
                "email_text": "A simulated email.",
                "reply_intent": "Ask for clarification.",
                "unexpected_field": "not allowed",
            },
        },
    ],
)
def test_generate_reply_rejects_invalid_requests(
    client,
    request_kwargs: dict[str, Any],
):
    """Out-of-contract reply requests must return HTTP 400."""
    response = client.post(
        "/api/generate-reply",
        **request_kwargs,
    )

    payload = response.get_json()

    assert response.status_code == 400
    assert payload["error"] == "invalid_request"
    assert payload["message"]


def test_reply_service_uses_deterministic_templates():
    """Direct service calls should remain deterministic."""
    first_payload = generate_reply(
        "A simulated email.",
        "Ask for clarification.",
    )

    second_payload = generate_reply(
        "A simulated email.",
        "Ask for clarification.",
    )

    assert first_payload == second_payload


# ============================================================
# Fixture integrity and privacy tests
# ============================================================

def test_fixture_counts_and_ids():
    """The local deterministic fixture bundle should remain frozen."""
    assert {
        email["id"]
        for email in SAMPLE_EMAILS
    } == {
        "E01",
        "E02",
        "E03",
        "E04",
        "E05",
        "E06",
    }

    assert {
        event["id"]
        for event in SAMPLE_EVENTS
    } == {
        "EV01",
        "EV02",
        "EV03",
        "EV04",
        "EV05",
    }


def test_fixture_privacy_boundary():
    """Curated fixtures must contain no real identity information."""
    fixture_text = json.dumps(
        {
            "emails": SAMPLE_EMAILS,
            "events": SAMPLE_EVENTS,
        }
    )

    fixture_text_lower = fixture_text.lower()

    assert re.search(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        fixture_text,
    ) is None

    assert re.search(
        r"\b\d{7,}\b",
        fixture_text,
    ) is None

    for forbidden_term in [
        "xjtlu",
        "xi'an jiaotong-liverpool",
        "gmail",
        "outlook",
        "oauth",
        "imap",
        "smtp",
    ]:
        assert forbidden_term not in fixture_text_lower


def test_direct_analysis_service_matches_endpoint_logic(client):
    """Direct and HTTP analysis calls should return the same result."""
    email_text = EMAIL_BY_ID["E04"]["email_text"]

    direct_payload = analyse_email(
        email_text
    )

    endpoint_payload = client.post(
        "/api/analyse-email",
        json={
            "email_text": email_text,
        },
    ).get_json()

    assert direct_payload == endpoint_payload
