const notesInput = document.getElementById("notes-input");
const fileInput = document.getElementById("file-input");
const lengthSelect = document.getElementById("length-select");
const modeSelect = document.getElementById("mode-select");
const summarizeBtn = document.getElementById("summarize-btn");
const statusText = document.getElementById("status-text");
const resultsEl = document.getElementById("results");
const metaBar = document.getElementById("meta-bar");

function formatLineBadges(lines) {
  if (!lines || lines.length === 0) return "";
  return `<span class="line-badge">${lines.map((n) => `L${n}`).join(", ")}</span>`;
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function renderList(sectionId, listId, items, formatter) {
  const section = document.getElementById(sectionId);
  const list = document.getElementById(listId);
  list.innerHTML = "";
  if (!items || items.length === 0) {
    section.classList.add("hidden");
    return;
  }
  items.forEach((item) => {
    const li = document.createElement("li");
    li.innerHTML = formatter(item);
    list.appendChild(li);
  });
  section.classList.remove("hidden");
}

function renderReport(data) {
  resultsEl.classList.remove("hidden");
  metaBar.textContent = `Source: ${data.source} | Method: ${data.method}`;

  renderList("summary-section", "summary-list", data.summary, (item) =>
    `${escapeHtml(item.text)} ${formatLineBadges(item.source_lines)}`
  );

  renderList("keypoints-section", "keypoints-list", data.key_points, (item) =>
    `${escapeHtml(item.text)} ${formatLineBadges(item.source_lines)}`
  );

  renderList("actions-section", "actions-list", data.action_items, (item) => {
    const owner = item.owner ? `<span class="meta-badge">Owner: ${escapeHtml(item.owner)}</span>` : "";
    const due = item.due_date ? `<span class="meta-badge">Due: ${escapeHtml(item.due_date)}</span>` : "";
    const done = item.completed ? `<span class="meta-badge">Done</span>` : "";
    return `${escapeHtml(item.task)} ${done}${owner}${due} ${formatLineBadges(item.source_lines)}`;
  });

  renderList("decisions-section", "decisions-list", data.decisions, (item) =>
    `${escapeHtml(item.decision)} ${formatLineBadges(item.source_lines)}`
  );

  const kwSection = document.getElementById("keywords-section");
  const kwList = document.getElementById("keywords-list");
  kwList.innerHTML = "";
  if (data.keywords && data.keywords.length > 0) {
    data.keywords.forEach((kw) => {
      const span = document.createElement("span");
      span.className = "tag";
      span.innerHTML = `${escapeHtml(kw.phrase)} ${formatLineBadges(kw.source_lines)}`;
      kwList.appendChild(span);
    });
    kwSection.classList.remove("hidden");
  } else {
    kwSection.classList.add("hidden");
  }
}

summarizeBtn.addEventListener("click", async () => {
  const length = lengthSelect.value;
  const mode = modeSelect.value;
  const file = fileInput.files[0];
  const text = notesInput.value.trim();

  if (!file && !text) {
    statusText.textContent = "Please paste some notes or choose a file.";
    return;
  }

  statusText.textContent = "Summarizing...";
  summarizeBtn.disabled = true;

  try {
    let response;
    if (file) {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("length", length);
      formData.append("mode", mode);
      response = await fetch("/summarize/file", { method: "POST", body: formData });
    } else {
      response = await fetch("/summarize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, length, mode }),
      });
    }

    const data = await response.json();
    if (!response.ok) {
      statusText.textContent = data.detail || "Error summarizing notes.";
      return;
    }
    statusText.textContent = "Done.";
    renderReport(data);
  } catch (err) {
    statusText.textContent = `Request failed: ${err.message}`;
  } finally {
    summarizeBtn.disabled = false;
  }
});
