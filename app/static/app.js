const notesGrid = document.querySelector("#notes-grid");
const noteSearch = document.querySelector("#note-search");
const noteDialog = document.querySelector("#note-dialog");
const noteForm = document.querySelector("#note-form");
const noteFormError = document.querySelector("#note-form-error");
const apiStatusNode = document.querySelector("#api-status");
const ollamaStatusNode = document.querySelector("#ollama-status");
const themeToggle = document.querySelector("#theme-toggle");
const askForm = document.querySelector("#ask-form");
const questionInput = document.querySelector("#question-input");

let notes = [];
let editingId = null;
let searchTimer = null;
let modelName = null;

function setStatus(node, state, label) {
  node.dataset.state = state;
  node.querySelector(".status-value").textContent = label;
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(path, {
      ...options,
      headers: { "Content-Type": "application/json", ...options.headers },
    });
  } catch {
    throw new Error("The API could not be reached. Check that the service is running.");
  }
  if (!response.ok) {
    let message = `Request failed (${response.status}).`;
    try {
      const payload = await response.json();
      message = typeof payload.detail === "string" ? payload.detail : message;
    } catch {
      // Keep the status based message when a response has no JSON body.
    }
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  if (response.status === 204) return null;
  return response.json();
}

function updateCount(count) {
  const label = `${count} ${count === 1 ? "note" : "notes"}`;
  document.querySelector("#note-total").textContent = label;
  document.querySelector("#rail-note-count").textContent = String(count);
  document.querySelector("#footer-count").textContent = String(count);
}

function makeIconButton(label, icon, className = "") {
  const button = document.createElement("button");
  button.type = "button";
  button.className = `mini-action ${className}`.trim();
  button.setAttribute("aria-label", label);
  button.title = label;
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", icon);
  svg.append(path);
  button.append(svg);
  return button;
}

function buildNoteCard(note, index) {
  const card = document.createElement("article");
  card.className = "note-card";
  card.style.animationDelay = `${Math.min(index * 35, 210)}ms`;

  const head = document.createElement("div");
  head.className = "note-card-head";
  const number = document.createElement("span");
  number.className = "note-number";
  number.textContent = `NOTE / ${String(note.id).padStart(2, "0")}`;
  const actions = document.createElement("div");
  actions.className = "note-actions";

  const edit = makeIconButton(`Edit ${note.title}`, "M14 5h5v5M19 5 10 14M5 7v12h12v-5", "edit");
  edit.addEventListener("click", () => openEditor(note));
  const remove = makeIconButton(`Delete ${note.title}`, "M4 7h16M9 7V4h6v3m3 0-.8 13H6.8L6 7m4 4v5m4-5v5", "delete");
  remove.addEventListener("click", () => deleteNote(note));
  actions.append(edit, remove);
  head.append(number, actions);

  const title = document.createElement("h3");
  title.textContent = note.title;
  const content = document.createElement("p");
  content.textContent = note.content;
  const foot = document.createElement("div");
  foot.className = "note-card-foot";
  foot.textContent = "Saved locally";

  card.append(head, title, content, foot);
  return card;
}

function renderNotes() {
  notesGrid.replaceChildren(...notes.map(buildNoteCard));
  updateCount(notes.length);
  const empty = document.querySelector("#empty-state");
  const searchEmpty = document.querySelector("#search-empty");
  const searching = Boolean(noteSearch.value.trim());
  empty.hidden = notes.length > 0 || searching;
  searchEmpty.hidden = notes.length > 0 || !searching;
  document.querySelector("#notes-status").textContent = `${notes.length} ${notes.length === 1 ? "note" : "notes"} shown`;
}

async function loadNotes() {
  const query = noteSearch.value.trim();
  const path = query ? `/notes?q=${encodeURIComponent(query)}` : "/notes";
  try {
    notes = await request(path);
    renderNotes();
  } catch (error) {
    setStatus(apiStatusNode, "offline", "Offline");
    notes = [];
    renderNotes();
    document.querySelector("#notes-status").textContent = error.message;
    const message = document.querySelector("#search-empty");
    message.hidden = false;
    message.querySelector("p").textContent = error.message;
  }
}

function showNoteError(message) {
  noteFormError.textContent = message;
  noteFormError.hidden = false;
}

function closeEditor() {
  noteDialog.close();
  noteForm.reset();
  noteFormError.hidden = true;
  noteFormError.textContent = "";
  editingId = null;
}

function openEditor(note = null) {
  editingId = note?.id ?? null;
  document.querySelector("#dialog-kicker").textContent = note ? "A considered edit" : "A new page";
  document.querySelector("#dialog-title").textContent = note ? "Shape the thought." : "Keep this thought.";
  document.querySelector("#note-save").firstChild.textContent = note ? "Save changes " : "Save note ";
  document.querySelector("#note-title").value = note?.title ?? "";
  document.querySelector("#note-content").value = note?.content ?? "";
  noteFormError.hidden = true;
  noteDialog.showModal();
  requestAnimationFrame(() => document.querySelector("#note-title").focus());
}

async function deleteNote(note) {
  if (!window.confirm(`Delete “${note.title}”? This cannot be undone.`)) return;
  try {
    await request(`/notes/${note.id}`, { method: "DELETE" });
    await loadNotes();
  } catch (error) {
    document.querySelector("#notes-status").textContent = error.message;
  }
}

noteForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  noteFormError.hidden = true;
  const title = document.querySelector("#note-title").value.trim();
  const content = document.querySelector("#note-content").value.trim();
  if (!title || !content) {
    showNoteError("Add a title and a note before saving.");
    return;
  }
  const button = document.querySelector("#note-save");
  button.disabled = true;
  try {
    await request(editingId ? `/notes/${editingId}` : "/notes", {
      method: editingId ? "PUT" : "POST",
      body: JSON.stringify({ title, content }),
    });
    closeEditor();
    await loadNotes();
  } catch (error) {
    showNoteError(error.message);
  } finally {
    button.disabled = false;
  }
});

async function loadHistory() {
  try {
    const history = await request("/ai/history");
    const list = document.querySelector("#history-list");
    document.querySelector("#history-empty").textContent = "Your conversations will gather here.";
    list.replaceChildren();
    document.querySelector("#history-count").textContent = String(history.length);
    document.querySelector("#history-empty").hidden = history.length > 0;
    history.slice(0, 8).forEach((item) => {
      const button = document.createElement("button");
      button.className = "history-item";
      button.type = "button";
      button.setAttribute("aria-label", `Show answer for: ${item.question}`);
      const question = document.createElement("span");
      question.className = "history-question";
      question.textContent = item.question;
      const meta = document.createElement("span");
      meta.className = "history-meta";
      const time = document.createElement("span");
      time.textContent = formatTime(item.created_at);
      const answerPreview = document.createElement("span");
      answerPreview.textContent = item.answer;
      meta.append(time, answerPreview);
      button.append(question, meta);
      button.addEventListener("click", () => showAnswer(item));
      list.append(button);
    });
  } catch {
    document.querySelector("#history-empty").textContent = "History is unavailable while the API is offline.";
  }
}

function formatTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Saved";
  return new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit" }).format(date);
}

function showAnswer(item) {
  document.querySelector("#answer-question").textContent = item.question;
  document.querySelector("#answer-text").textContent = item.answer;
  document.querySelector("#answer-time").textContent = formatTime(item.created_at);
  document.querySelector("#answer-card").hidden = false;
}

askForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = questionInput.value.trim();
  if (!question) {
    questionInput.focus();
    return;
  }
  const button = document.querySelector("#ask-button");
  const feedback = document.querySelector("#ai-feedback");
  button.disabled = true;
  button.querySelector(".send-label").textContent = "Thinking";
  feedback.hidden = true;
  document.querySelector("#answer-card").hidden = true;
  try {
    const answer = await request("/ai/ask", { method: "POST", body: JSON.stringify({ question }) });
    showAnswer(answer);
    questionInput.value = "";
    await loadHistory();
  } catch (error) {
    feedback.textContent = error.message;
    feedback.dataset.kind = "error";
    feedback.hidden = false;
    if (error.status === 503) {
      setStatus(ollamaStatusNode, "offline", "Unavailable");
      document.querySelector("#model-caption").textContent = "Local model unavailable";
    }
  } finally {
    button.disabled = false;
    button.querySelector(".send-label").textContent = "Ask";
  }
});

async function refreshServiceStatus() {
  try {
    await request("/health");
    setStatus(apiStatusNode, "ready", "Online");
  } catch {
    setStatus(apiStatusNode, "offline", "Offline");
  }
  try {
    const status = await request("/ai/status");
    modelName = status.model;
    const label = status.status === "ready" ? "Ready" : status.status === "offline" ? "Offline" : "Model missing";
    setStatus(ollamaStatusNode, status.status, label);
    document.querySelector("#model-caption").textContent = `${status.model} · ${label.toLowerCase()}`;
    document.querySelector("#footer-model").textContent = status.model;
  } catch {
    setStatus(ollamaStatusNode, "offline", "Unavailable");
    document.querySelector("#model-caption").textContent = "Model status unavailable";
    document.querySelector("#footer-model").textContent = "unavailable";
  }
}

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const dark = theme === "dark";
  themeToggle.setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
  themeToggle.title = dark ? "Switch to light theme" : "Switch to dark theme";
  document.querySelector('meta[name="theme-color"]').content = dark ? "#1d211c" : "#f1eee7";
  try { localStorage.setItem("folio-theme", theme); } catch { /* Theme remains usable when storage is disabled. */ }
}

themeToggle.addEventListener("click", () => {
  setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
});
document.querySelector("#new-note-button").addEventListener("click", () => openEditor());
document.querySelector("#empty-create-button").addEventListener("click", () => openEditor());
document.querySelector("#dialog-close").addEventListener("click", closeEditor);
document.querySelector("#dialog-cancel").addEventListener("click", closeEditor);
document.querySelector("#clear-search-button").addEventListener("click", () => {
  noteSearch.value = "";
  loadNotes();
  noteSearch.focus();
});
noteDialog.addEventListener("click", (event) => {
  if (event.target === noteDialog) closeEditor();
});
noteSearch.addEventListener("input", () => {
  window.clearTimeout(searchTimer);
  searchTimer = window.setTimeout(loadNotes, 180);
});
document.addEventListener("keydown", (event) => {
  if (event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
    event.preventDefault();
    noteSearch.focus();
  }
});

try {
  const savedTheme = localStorage.getItem("folio-theme");
  if (savedTheme === "dark" || savedTheme === "light") setTheme(savedTheme);
  else if (window.matchMedia?.("(prefers-color-scheme: dark)").matches) setTheme("dark");
} catch { /* The default light theme does not depend on storage. */ }

refreshServiceStatus();
loadNotes();
loadHistory();
window.setInterval(refreshServiceStatus, 20_000);
