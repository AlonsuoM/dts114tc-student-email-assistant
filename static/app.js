"use strict";

const emailText = document.querySelector("#email-text");
const replyIntent = document.querySelector("#reply-intent");
const draftReply = document.querySelector("#draft-reply");

const analysisForm = document.querySelector("#analysis-form");
const replyForm = document.querySelector("#reply-form");

const analysisStatus = document.querySelector("#analysis-status");
const replyStatus = document.querySelector("#reply-status");

const summaryList = document.querySelector("#summary-list");
const actionItems = document.querySelector("#action-items");
const eventRecommendations = document.querySelector("#event-recommendations");
const reviewChecklist = document.querySelector("#review-checklist");

const emailCharacterCount = document.querySelector("#email-character-count");
const replyCharacterCount = document.querySelector("#reply-character-count");

const demoInputs = {
  deadline: [
    "Subject: Coursework submission reminder",
    "",
    "Please submit the coursework by Friday 19 June at 17:00.",
    "Complete the final writing checklist before uploading the document",
    "to the module portal. This deadline applies to all students",
    "enrolled on the module."
  ].join("\n"),

  room: [
    "Subject: Tutorial room change",
    "",
    "The Tuesday tutorial at 14:00 has moved to Room TC-302",
    "instead of Room TC-201. Please attend the session in the",
    "updated room."
  ].join("\n"),

  career: [
    "Subject: Internship preparation opportunity",
    "",
    "Students interested in internships, placements, CV writing,",
    "and interview preparation may register for an upcoming",
    "career development session."
  ].join("\n")
};

function clearElement(element) {
  while (element.firstChild) {
    element.removeChild(element.firstChild);
  }
}

function createTextElement(tagName, text, className = "") {
  const element = document.createElement(tagName);

  if (className) {
    element.className = className;
  }

  element.textContent = text;

  return element;
}

function showStatus(element, message, kind = "") {
  element.textContent = message;
  element.className = "status-message";

  if (kind) {
    element.classList.add(kind);
  }
}

async function requestJson(url, options) {
  const response = await fetch(url, options);
  const payload = await response.json();

  if (!response.ok) {
    const message = payload.message || "The request could not be completed.";
    throw new Error(message);
  }

  return payload;
}

function renderSummary(summary) {
  clearElement(summaryList);
  summaryList.className = "content-list";

  if (!Array.isArray(summary) || summary.length === 0) {
    summaryList.classList.add("empty-state");
    summaryList.appendChild(
      createTextElement("li", "No summary points were returned.")
    );
    return;
  }

  summary.forEach((item) => {
    summaryList.appendChild(
      createTextElement("li", item)
    );
  });
}

function renderActionItems(items) {
  clearElement(actionItems);
  actionItems.className = "stacked-content";

  if (!Array.isArray(items) || items.length === 0) {
    actionItems.classList.add("empty-state");
    actionItems.appendChild(
      createTextElement("p", "No action items were identified.")
    );
    return;
  }

  items.forEach((item) => {
    const card = document.createElement("article");
    card.className = "action-item";

    card.appendChild(
      createTextElement("strong", item.action)
    );

    const metadata = document.createElement("div");
    metadata.className = "metadata";

    [
      ["Date", item.due_date],
      ["Time", item.due_time],
      ["Location", item.location]
    ].forEach(([label, value]) => {
      if (value) {
        metadata.appendChild(
          createTextElement("span", `${label}: ${value}`)
        );
      }
    });

    if (metadata.childNodes.length > 0) {
      card.appendChild(metadata);
    }

    card.appendChild(
      createTextElement(
        "p",
        `Evidence: ${item.evidence_snippet}`,
        "evidence-snippet"
      )
    );

    actionItems.appendChild(card);
  });
}

function renderEvents(events) {
  clearElement(eventRecommendations);
  eventRecommendations.className = "event-grid";

  if (!Array.isArray(events) || events.length === 0) {
    eventRecommendations.classList.add("empty-state");
    eventRecommendations.appendChild(
      createTextElement(
        "p",
        "No relevant sample campus events were identified."
      )
    );
    return;
  }

  events.forEach((event) => {
    const card = document.createElement("article");
    card.className = "event-card";

    card.appendChild(
      createTextElement("h3", event.title)
    );

    card.appendChild(
      createTextElement(
        "p",
        `${event.datetime} · ${event.location}`
      )
    );

    const metadata = document.createElement("div");
    metadata.className = "metadata";

    event.tags.forEach((tag) => {
      metadata.appendChild(
        createTextElement("span", tag)
      );
    });

    card.appendChild(metadata);

    card.appendChild(
      createTextElement(
        "p",
        event.match_reason,
        "match-reason"
      )
    );

    eventRecommendations.appendChild(card);
  });
}

function renderReviewChecklist(items) {
  clearElement(reviewChecklist);
  reviewChecklist.className = "content-list";

  if (!Array.isArray(items) || items.length === 0) {
    reviewChecklist.classList.add("empty-state");
    reviewChecklist.appendChild(
      createTextElement(
        "li",
        "No review checklist was returned."
      )
    );
    return;
  }

  items.forEach((item) => {
    reviewChecklist.appendChild(
      createTextElement("li", item)
    );
  });
}

document.querySelectorAll("[data-demo-id]").forEach((button) => {
  button.addEventListener("click", () => {
    emailText.value = demoInputs[button.dataset.demoId];
    emailCharacterCount.textContent = String(emailText.value.length);

    showStatus(
      analysisStatus,
      "Simulated email loaded. Select Analyse email to continue.",
      "success"
    );

    emailText.focus();
  });
});

emailText.addEventListener("input", () => {
  emailCharacterCount.textContent = String(emailText.value.length);
});

replyIntent.addEventListener("input", () => {
  replyCharacterCount.textContent = String(replyIntent.value.length);
});

analysisForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  showStatus(
    analysisStatus,
    "Analysing the pasted email..."
  );

  try {
    const payload = await requestJson(
      "/api/analyse-email",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          email_text: emailText.value
        })
      }
    );

    renderSummary(payload.summary);
    renderActionItems(payload.action_items);
    renderEvents(payload.recommended_events);

    showStatus(
      analysisStatus,
      "Analysis complete. Review the transparent results below.",
      "success"
    );
  } catch (error) {
    showStatus(
      analysisStatus,
      error.message,
      "error"
    );
  }
});

replyForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  showStatus(
    replyStatus,
    "Generating an editable draft..."
  );

  try {
    const payload = await requestJson(
      "/api/generate-reply",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          email_text: emailText.value,
          reply_intent: replyIntent.value
        })
      }
    );

    draftReply.value = payload.draft_reply;
    renderReviewChecklist(payload.review_checklist);

    showStatus(
      replyStatus,
      "Draft generated. Review and edit it manually before external use.",
      "success"
    );
  } catch (error) {
    showStatus(
      replyStatus,
      error.message,
      "error"
    );
  }
});
