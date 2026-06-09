---
title: DTS114TC Student Email Assistant
emoji: 📧
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 5000
pinned: false
---

# Student Email Assistant Prototype

DTS114TC CW-Software-Component generated application.

This repository contains the generated Flask API and website for a
student-facing email assistant prototype. The prototype analyses anonymised
or simulated university-style emails and returns:

- concise summaries;
- extracted action items;
- relevant sample campus event recommendations; and
- editable reply drafts for manual human review.

## Safety Boundary

This prototype is intentionally scope-controlled.

- It does not connect to a real mailbox.
- It does not request OAuth, IMAP, SMTP, Gmail, Outlook, or university email credentials.
- It does not store personal inbox content.
- Browser responses use `Cache-Control: no-store` to reduce local caching of pasted-email content.
- It does not automatically send emails.
- Reply drafts must be reviewed, edited, copied, and used manually outside the prototype.
- Event recommendations come only from a bundled local sample catalogue.

## Application Routes

| Method | Route | Purpose |
|---|---|---|
| GET | `/` | Student-facing dashboard |
| GET | `/api/health` | Health-check endpoint |
| POST | `/api/analyse-email` | Analyse one pasted email |
| POST | `/api/generate-reply` | Generate an editable reply draft |

## Local Run

```bash
pip install -r requirements.txt
python app.py
```

Then open:

```text
http://127.0.0.1:5000
```

## Run Tests

```bash
pytest -q
```

Expected result:

```text
43 passed
```

## Docker Run

Build the image:

```bash
docker build -t dts114tc-email-assistant:local .
```

Run the container:

```bash
docker run --rm -d --name dts114tc-email-assistant -p 8000:5000 dts114tc-email-assistant:local
```

Verify the health endpoint:

```bash
curl http://127.0.0.1:8000/api/health
```

## CI/CD

GitHub Actions runs the automated pytest suite on every push and pull request to
the main branch.

Workflow file:

```text
.github/workflows/ci.yml
```

## Project Structure

```text
.
|-- app.py
|-- data/
|-- services/
|-- static/
|-- templates/
|-- tests/
|-- Dockerfile
|-- .dockerignore
|-- pytest.ini
|-- requirements.txt
`-- README.md
```

## Development Methodology

The prototype follows an AI-DLC-informed, human-in-the-loop, iterative
development process:

1. define a scoped business problem;
2. generate requirements and software artefacts;
3. model the system with UML;
4. validate generated artefacts through human review and automated tests;
5. package the generated runtime for deployment; and
6. verify the deployed service.

Generation is not treated as validation. Testing, traceability, version
control, CI/CD, and deployment checks are used to make AI-generated artefacts
reliable.

## Verified Cloud Deployment

This project has been deployed as a Flask web application on Hugging Face Spaces.

- Repository: https://github.com/AlonsuoM/dts114tc-student-email-assistant
- Deployed application: https://alonsuomiao-dts114tc-student-email-assistant.hf.space
- Health endpoint: https://alonsuomiao-dts114tc-student-email-assistant.hf.space/api/health
- CI/CD: GitHub Actions runs the pytest suite before deployment.
- Deployment strategy: CI-gated deployment from GitHub `main` to Hugging Face Spaces.
- Safety boundary: the prototype uses anonymised or simulated email text, does not log in to a real mailbox, and does not automatically send emails.
- Human review: generated reply text is draft-only and must be reviewed by the student before external use.
