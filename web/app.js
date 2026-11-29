const MODES = {
  socratic: {
    pill: "Multi-Turn • Streaming",
    description:
      "Guides you step-by-step with transparent reasoning and one question at a time—without spoiling the answer.",
    emptyTitle: "What are we working through today?",
    emptySubtitle:
      "Share a math problem, science concept, or coding question to start a guided Socratic session.",
    placeholder: "Ask a question or share a problem (e.g., 2x + 7 = 19)...",
    starters: [
      "Help me solve 2x + 7 = 19",
      "How do I find the area of a circle with radius 5?",
      "Explain why recursion needs a base case",
    ],
  },
  quick: {
    pill: "Single-Line • Strict JSON",
    description:
      'Returns concise single-word or single-line answers validated against {"answer": "<response>"}.',
    emptyTitle: "Need a fast, zero-fluff answer?",
    emptySubtitle:
      "Ask any factual or calculation question to get a single-line response and raw JSON output.",
    placeholder: "Ask a concise question (e.g., Chemical formula of water)...",
    starters: [
      "2+2=",
      "Chemical formula of water",
      "Capital of Japan",
      "Speed of light in vacuum",
    ],
  },
};

const state = {
  mode: "socratic",
  isBusy: false,
  sessions: {
    socratic: { sessionId: null, messages: [] },
    quick: { messages: [] },
  },
};

const chatFeed = document.getElementById("chat-feed");
const emptyState = document.getElementById("empty-state");
const emptyTitle = document.getElementById("empty-title");
const emptySubtitle = document.getElementById("empty-subtitle");
const starterChips = document.getElementById("starter-chips");
const modePill = document.getElementById("mode-pill");
const modeDescription = document.getElementById("mode-description");
const promptInput = document.getElementById("prompt-input");
const sendBtn = document.getElementById("send-btn");
const composer = document.getElementById("composer");
const newSessionBtn = document.getElementById("new-session-btn");
const themeToggle = document.getElementById("theme-toggle");
const themeIcon = document.getElementById("theme-icon");
const modeButtons = document.querySelectorAll(".mode-btn");

function escapeHtml(text) {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function renderInlineMarkdown(escaped) {
  return escaped
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/\*([^*]+)\*/g, "<em>$1</em>");
}

function renderMarkdown(rawText) {
  const lines = escapeHtml(rawText).split("\n");
  const html = [];
  let inList = false;

  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) {
      if (inList) {
        html.push("</ul>");
        inList = false;
      }
      continue;
    }

    if (trimmed.startsWith("### ")) {
      if (inList) {
        html.push("</ul>");
        inList = false;
      }
      html.push(`<h4>${renderInlineMarkdown(trimmed.slice(4))}</h4>`);
    } else if (trimmed.startsWith("## ") || trimmed.startsWith("# ")) {
      if (inList) {
        html.push("</ul>");
        inList = false;
      }
      const heading = trimmed.replace(/^#+\s*/, "");
      html.push(`<h3>${renderInlineMarkdown(heading)}</h3>`);
    } else if (/^[-*]\s+/.test(trimmed)) {
      if (!inList) {
        html.push("<ul>");
        inList = true;
      }
      html.push(`<li>${renderInlineMarkdown(trimmed.replace(/^[-*]\s+/, ""))}</li>`);
    } else if (/^\d+\.\s+/.test(trimmed)) {
      if (!inList) {
        html.push("<ul>");
        inList = true;
      }
      html.push(`<li>${renderInlineMarkdown(trimmed.replace(/^\d+\.\s+/, ""))}</li>`);
    } else {
      if (inList) {
        html.push("</ul>");
        inList = false;
      }
      html.push(`<p>${renderInlineMarkdown(trimmed)}</p>`);
    }
  }

  if (inList) {
    html.push("</ul>");
  }
  return html.join("");
}

function formatSocraticResponse(text) {
  const markerRegex = /(###\s*(?:Thinking Process|Step-by-Step Logic)[^\n]*\n[\s\S]*?)(\n\n(?![\s\S]*###\s*(?:Thinking Process|Step-by-Step Logic))[\s\S]*)/i;
  const match = text.match(markerRegex);
  if (!match) {
    return renderMarkdown(text);
  }
  const thinkingPart = match[1].replace(/^###\s*[^\n]+\n?/, "").trim();
  const mainPart = match[2].trim();

  if (!thinkingPart || !mainPart) {
    return renderMarkdown(text);
  }

  return `
    <details class="thinking-box" open>
      <summary>Step-by-Step Logic</summary>
      <div class="thinking-content">${renderMarkdown(thinkingPart)}</div>
    </details>
    <div>${renderMarkdown(mainPart)}</div>
  `;
}

function scrollToBottom() {
  chatFeed.scrollTop = chatFeed.scrollHeight;
}

function createMessageElement(msg) {
  const wrapper = document.createElement("div");
  wrapper.className = `message ${msg.role}`;

  const roleLabel = document.createElement("div");
  roleLabel.className = "message-role";
  roleLabel.textContent = msg.role === "student" ? "You" : "Tutor";
  wrapper.appendChild(roleLabel);

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  updateBubbleContent(bubble, msg);
  wrapper.appendChild(bubble);

  return wrapper;
}

function updateBubbleContent(bubble, msg) {
  if (msg.error) {
    bubble.innerHTML = `<span class="error-text">${escapeHtml(msg.error)}</span>`;
    return;
  }

  if (msg.loading && !msg.text) {
    bubble.innerHTML = '<div class="typing-dots"><span></span><span></span><span></span></div>';
    return;
  }

  if (msg.role === "student") {
    bubble.textContent = msg.text;
    return;
  }

  if (msg.mode === "quick" && msg.jsonResult) {
    const jsonString = JSON.stringify(msg.jsonResult);
    bubble.innerHTML = `
      <div class="quick-answer-value">${escapeHtml(msg.jsonResult.answer || "")}</div>
      <div class="json-card">
        <code>${escapeHtml(jsonString)}</code>
        <button class="copy-btn" type="button">Copy JSON</button>
      </div>
    `;
    const copyBtn = bubble.querySelector(".copy-btn");
    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(jsonString);
        copyBtn.textContent = "Copied!";
        setTimeout(() => {
          copyBtn.textContent = "Copy JSON";
        }, 1200);
      } catch {
        copyBtn.textContent = "Copy failed";
      }
    });
    return;
  }

  bubble.innerHTML = formatSocraticResponse(msg.text || "");
}

function renderFeed() {
  const activeMessages = state.sessions[state.mode].messages;
  chatFeed.innerHTML = "";

  if (activeMessages.length === 0) {
    chatFeed.appendChild(emptyState);
    emptyState.hidden = false;
    return;
  }

  emptyState.hidden = true;
  for (const msg of activeMessages) {
    chatFeed.appendChild(createMessageElement(msg));
  }
  scrollToBottom();
}

function applyModeUI() {
  const cfg = MODES[state.mode];
  modePill.textContent = cfg.pill;
  modeDescription.textContent = cfg.description;
  emptyTitle.textContent = cfg.emptyTitle;
  emptySubtitle.textContent = cfg.emptySubtitle;
  promptInput.placeholder = cfg.placeholder;

  starterChips.innerHTML = "";
  for (const starter of cfg.starters) {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.textContent = starter;
    chip.addEventListener("click", () => {
      if (state.isBusy) return;
      promptInput.value = starter;
      sendPrompt(starter);
    });
    starterChips.appendChild(chip);
  }

  modeButtons.forEach((btn) => {
    const isActive = btn.dataset.mode === state.mode;
    btn.classList.toggle("active", isActive);
    btn.setAttribute("aria-selected", String(isActive));
  });

  renderFeed();
}

function setBusy(busy) {
  state.isBusy = busy;
  sendBtn.disabled = busy;
  promptInput.disabled = busy;
  if (!busy) {
    promptInput.focus();
  }
}

async function sendQuickAsk(question, tutorMsg, bubbleEl) {
  const response = await fetch("/api/quick-ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });

  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.error || "Request failed.");
  }
  tutorMsg.loading = false;
  tutorMsg.jsonResult = payload.result;
  tutorMsg.text = payload.result?.answer || "";
  updateBubbleContent(bubbleEl, tutorMsg);
}

async function sendSocraticChat(message, tutorMsg, bubbleEl) {
  const response = await fetch("/api/socratic/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      session_id: state.sessions.socratic.sessionId,
      message,
    }),
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(payload.error || "Failed to stream tutor response.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let boundary = buffer.indexOf("\n\n");
    while (boundary !== -1) {
      const rawEvent = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary + 2);
      boundary = buffer.indexOf("\n\n");

      let eventType = "message";
      let dataStr = "";
      for (const line of rawEvent.split("\n")) {
        if (line.startsWith("event:")) {
          eventType = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataStr += line.slice(5).trim();
        }
      }

      if (!dataStr) continue;
      const data = JSON.parse(dataStr);

      if (eventType === "session" && data.session_id) {
        state.sessions.socratic.sessionId = data.session_id;
      } else if (eventType === "chunk" && data.text) {
        tutorMsg.loading = false;
        tutorMsg.text += data.text;
        updateBubbleContent(bubbleEl, tutorMsg);
        scrollToBottom();
      } else if (eventType === "error") {
        throw new Error(data.error || "Streaming error.");
      }
    }
  }

  tutorMsg.loading = false;
  if (!tutorMsg.text) {
    tutorMsg.error = "No response received from the tutor.";
  }
  updateBubbleContent(bubbleEl, tutorMsg);
}

async function sendPrompt(rawText) {
  const text = rawText.trim();
  if (!text || state.isBusy) return;

  const currentMode = state.mode;
  const bucket = state.sessions[currentMode];

  bucket.messages.push({ role: "student", mode: currentMode, text });
  const tutorMsg = { role: "tutor", mode: currentMode, text: "", loading: true };
  bucket.messages.push(tutorMsg);

  promptInput.value = "";
  promptInput.style.height = "auto";
  renderFeed();

  const tutorBubble = chatFeed.lastElementChild?.querySelector(".bubble");
  setBusy(true);

  try {
    if (currentMode === "quick") {
      await sendQuickAsk(text, tutorMsg, tutorBubble);
    } else {
      await sendSocraticChat(text, tutorMsg, tutorBubble);
    }
  } catch (err) {
    tutorMsg.loading = false;
    tutorMsg.error = err.message || "Something went wrong.";
    if (tutorBubble) {
      updateBubbleContent(tutorBubble, tutorMsg);
    }
  } finally {
    setBusy(false);
    scrollToBottom();
  }
}

composer.addEventListener("submit", (event) => {
  event.preventDefault();
  sendPrompt(promptInput.value);
});

promptInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendPrompt(promptInput.value);
  }
});

promptInput.addEventListener("input", () => {
  promptInput.style.height = "auto";
  promptInput.style.height = `${Math.min(promptInput.scrollHeight, 160)}px`;
});

modeButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    if (state.isBusy || btn.dataset.mode === state.mode) return;
    state.mode = btn.dataset.mode;
    applyModeUI();
  });
});

newSessionBtn.addEventListener("click", async () => {
  if (state.isBusy) return;
  if (state.mode === "socratic") {
    const oldId = state.sessions.socratic.sessionId;
    state.sessions.socratic = { sessionId: null, messages: [] };
    if (oldId) {
      fetch("/api/socratic/reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: oldId }),
      }).catch(() => {});
    }
  } else {
    state.sessions.quick.messages = [];
  }
  renderFeed();
});

function setTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("py_tutor_theme", theme);
  themeIcon.textContent = theme === "dark" ? "☀" : "☾";
}

themeToggle.addEventListener("click", () => {
  const current = document.documentElement.getAttribute("data-theme") || "light";
  setTheme(current === "dark" ? "light" : "dark");
});

setTheme(localStorage.getItem("py_tutor_theme") || "light");
applyModeUI();
