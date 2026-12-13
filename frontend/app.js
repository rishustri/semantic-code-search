const form = document.querySelector("#search-form");
const input = document.querySelector("#query");
const button = document.querySelector("#search-button");
const liveStatus = document.querySelector("#status");
const visibleStatus = document.querySelector("#result-status");
const visibleStatusText = document.querySelector("#status-text");
const resultsBox = document.querySelector("#results");
const corpusInfo = document.querySelector("#corpus-info");
const snippetTotal = document.querySelector("#snippet-total");
const resultsHeading = document.querySelector("#results-heading");
const toast = document.querySelector("#toast");
let toastTimeout;

function setStatus(message, mode = "ready") {
  liveStatus.textContent = message;
  visibleStatusText.textContent = message;
  visibleStatus.classList.toggle("is-loading", mode === "loading");
  visibleStatus.classList.toggle("is-error", mode === "error");
  visibleStatus.classList.toggle("is-ready", mode === "ready");
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("is-visible");
  window.clearTimeout(toastTimeout);
  toastTimeout = window.setTimeout(() => toast.classList.remove("is-visible"), 2200);
}

function repositoryFor(file) {
  const path = String(file || "").toLowerCase();
  if (path.includes("requests")) return "Requests";
  if (path.includes("flask")) return "Flask";
  if (path.includes("scikit-learn") || path.includes("sklearn")) return "scikit-learn";
  return "Python source";
}

function renderEmpty(query) {
  const empty = document.createElement("div");
  empty.className = "empty";
  const mark = document.createElement("span");
  mark.className = "empty-mark";
  mark.textContent = "⌕";
  const title = document.createElement("strong");
  title.textContent = "No snippets found for that search";
  const description = document.createElement("p");
  description.textContent = `We couldn’t find a close match for “${query}”. Try describing the task with different words or use one of the suggested searches above.`;
  empty.append(mark, title, description);
  resultsBox.replaceChildren(empty);
}

function renderResults(results) {
  resultsBox.replaceChildren();

  if (!results.length) {
    renderEmpty(input.value.trim());
    return;
  }

  results.forEach((result, index) => {
    const card = document.createElement("article");
    card.className = "result-card";
    card.style.animationDelay = `${Math.min(index * 45, 270)}ms`;

    const heading = document.createElement("div");
    heading.className = "result-heading";

    const rank = document.createElement("span");
    rank.className = "result-rank";
    rank.textContent = String(result.rank || index + 1).padStart(2, "0");
    rank.setAttribute("aria-label", `Result ${result.rank || index + 1}`);

    const meta = document.createElement("div");
    meta.className = "result-source-meta";

    const repository = document.createElement("div");
    repository.className = "result-repo";
    repository.textContent = repositoryFor(result.file);

    const location = document.createElement("a");
    location.className = "result-location";
    location.textContent = result.file || "Unknown source file";
    if (result.source_url) {
      location.href = result.source_url;
      location.target = "_blank";
      location.rel = "noopener noreferrer";
      location.title = "Open the original source file";
    } else {
      location.removeAttribute("href");
    }
    meta.append(repository, location);

    const lines = document.createElement("span");
    lines.className = "result-lines";
    lines.textContent = `${result.lines ?? "—"} lines`;

    const copy = document.createElement("button");
    copy.className = "copy-button";
    copy.type = "button";
    copy.textContent = "⧉";
    copy.setAttribute("aria-label", "Copy code snippet");
    copy.title = "Copy snippet";
    copy.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(result.code || "");
        copy.textContent = "✓";
        copy.classList.add("copied");
        copy.setAttribute("aria-label", "Snippet copied");
        showToast("Code snippet copied");
        window.setTimeout(() => {
          copy.textContent = "⧉";
          copy.classList.remove("copied");
          copy.setAttribute("aria-label", "Copy code snippet");
        }, 1600);
      } catch (_error) {
        showToast("Copy isn’t available in this browser. Select the code to copy it.");
      }
    });

    heading.append(rank, meta, lines, copy);

    const pre = document.createElement("pre");
    const code = document.createElement("code");
    code.textContent = result.code || "";
    pre.append(code);

    const footer = document.createElement("div");
    footer.className = "result-footer";
    const footerLabel = document.createElement("span");
    footerLabel.textContent = "CODE SNIPPET";
    const footerSource = document.createElement("span");
    footerSource.textContent = result.source_url ? "OPEN ORIGINAL ↗" : "SOURCE DETAILS";
    footer.append(footerLabel, footerSource);

    card.append(heading, pre, footer);
    resultsBox.append(card);
  });
}

function showLoading() {
  resultsBox.replaceChildren();
  for (let i = 0; i < 3; i += 1) {
    const skeleton = document.createElement("div");
    skeleton.className = "skeleton";
    resultsBox.append(skeleton);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = input.value.trim();
  if (query.length < 2) {
    setStatus("Enter at least two characters to search.", "error");
    input.focus();
    return;
  }

  button.disabled = true;
  setStatus("Searching the index…", "loading");
  resultsHeading.textContent = "Finding useful matches…";
  showLoading();

  try {
    const params = new URLSearchParams({ q: query, limit: "10" });
    const response = await fetch("/api/search?" + params.toString());
    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.detail || "Search could not be completed.");
    }

    renderResults(payload.results || []);
    if (payload.count) {
      resultsHeading.textContent = `Matches for “${payload.query || query}”`;
      setStatus(`${payload.count} snippets found`, "ready");
    } else {
      resultsHeading.textContent = "Keep exploring.";
      setStatus("No close matches", "ready");
    }
  } catch (error) {
    resultsBox.replaceChildren();
    resultsHeading.textContent = "Search is taking a break.";
    const empty = document.createElement("div");
    empty.className = "empty";
    const title = document.createElement("strong");
    title.textContent = "Couldn’t reach the search service";
    const description = document.createElement("p");
    description.textContent = error.message || "Please try again in a moment.";
    empty.append(title, description);
    resultsBox.append(empty);
    setStatus("Search service unavailable", "error");
  } finally {
    button.disabled = false;
  }
});

document.querySelectorAll(".suggestion[data-query]").forEach((suggestion) => {
  suggestion.addEventListener("click", () => {
    input.value = suggestion.dataset.query;
    form.requestSubmit();
  });
});

window.addEventListener("keydown", (event) => {
  const shortcut = (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k";
  const slashShortcut = event.key === "/" && !["INPUT", "TEXTAREA"].includes(document.activeElement?.tagName);
  if (shortcut || slashShortcut) {
    event.preventDefault();
    input.focus();
  }
});

fetch("/api/health")
  .then((response) => {
    if (!response.ok) throw new Error("Search service unavailable");
    return response.json();
  })
  .then((health) => {
    const count = Number(health.snippets || 0);
    const formattedCount = count.toLocaleString();
    corpusInfo.textContent = `${formattedCount} snippets indexed`;
    snippetTotal.textContent = formattedCount;
    if (health.status === "ready") {
      setStatus("Search index is ready", "ready");
    } else {
      setStatus("Search index is starting…", "loading");
    }
  })
  .catch(() => {
    corpusInfo.textContent = "Index connection unavailable";
    setStatus("Waiting for the search service", "error");
  });
