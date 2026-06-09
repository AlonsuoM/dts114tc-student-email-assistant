"""Flask API for the generated Student Email Assistant Prototype."""

from __future__ import annotations

from typing import Any

from flask import Flask, jsonify, render_template, request

from services.analysis_service import analyse_email
from services.reply_service import generate_reply


app = Flask(__name__)

@app.after_request
def add_no_store_header(response):
    """Prevent browsers from caching pasted-email responses."""
    response.headers["Cache-Control"] = "no-store"
    return response


def _error_response(message: str):
    """Return the documented HTTP 400 JSON structure."""
    return (
        jsonify(
            {
                "error": "invalid_request",
                "message": message,
            }
        ),
        400,
    )


def _read_json_object(
    required_fields: set[str],
    allowed_fields: set[str],
):
    """Validate that the request body is a strict JSON object."""
    if not request.is_json:
        return (
            None,
            _error_response(
                "Request body must use application/json."
            ),
        )

    payload = request.get_json(
        silent=True
    )

    if not isinstance(payload, dict):
        return (
            None,
            _error_response(
                "Request body must be a valid JSON object."
            ),
        )

    payload_fields = set(payload.keys())

    missing_fields = required_fields - payload_fields
    extra_fields = payload_fields - allowed_fields

    if missing_fields:
        return (
            None,
            _error_response(
                "Missing required field(s): "
                + ", ".join(
                    sorted(missing_fields)
                )
            ),
        )

    if extra_fields:
        return (
            None,
            _error_response(
                "Unexpected field(s): "
                + ", ".join(
                    sorted(extra_fields)
                )
            ),
        )

    return payload, None


def _validate_text_field(
    payload: dict[str, Any],
    field_name: str,
    maximum_length: int,
):
    """Validate a required trimmed string field."""
    value = payload.get(field_name)

    if not isinstance(value, str):
        return (
            None,
            _error_response(
                f"{field_name} must be a string."
            ),
        )

    value = value.strip()

    if not value:
        return (
            None,
            _error_response(
                f"{field_name} must not be empty."
            ),
        )

    if len(value) > maximum_length:
        return (
            None,
            _error_response(
                f"{field_name} must not exceed "
                f"{maximum_length} characters."
            ),
        )

    return value, None


@app.get("/")
def dashboard():
    """Serve the generated website."""
    return render_template(
        "index.html"
    )


@app.get("/api/health")
def health():
    """Return deployment health information."""
    return jsonify(
        {
            "status": "ok",
            "service": "student-email-assistant",
            "version": "1.0.0",
        }
    )


@app.post("/api/analyse-email")
def analyse_email_endpoint():
    """Analyse one pasted anonymised or simulated email."""
    payload, error = _read_json_object(
        required_fields={
            "email_text",
        },
        allowed_fields={
            "email_text",
        },
    )

    if error is not None:
        return error

    email_text, error = _validate_text_field(
        payload,
        "email_text",
        5000,
    )

    if error is not None:
        return error

    return jsonify(
        analyse_email(
            email_text
        )
    )


@app.post("/api/generate-reply")
def generate_reply_endpoint():
    """Generate a reply draft for manual review only."""
    payload, error = _read_json_object(
        required_fields={
            "email_text",
            "reply_intent",
        },
        allowed_fields={
            "email_text",
            "reply_intent",
        },
    )

    if error is not None:
        return error

    email_text, error = _validate_text_field(
        payload,
        "email_text",
        5000,
    )

    if error is not None:
        return error

    reply_intent, error = _validate_text_field(
        payload,
        "reply_intent",
        500,
    )

    if error is not None:
        return error

    return jsonify(
        generate_reply(
            email_text,
            reply_intent,
        )
    )


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
    )
