const form = document.querySelector("#search-form");
const input = document.querySelector("#query");
const button = document.querySelector("#search-button");
const statusBox = document.querySelector("#status");
const resultsBox = document.querySelector("#results");
const corpusInfo = document.querySelector("#corpus-info");

function showMessage(message) {
  statusBox.textContent = message;
}

function renderResults(results) {
  resultsBox.replaceChildren();

  if (!results.length) {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.textContent = "No matching snippets found. Try different words.";
    resultsBox.append(empty);
    return;
  }

  for (const result of results) {
    const card = document.createElement("article");
    card.className = "result-card";

    const heading = document.createElement("div");
    heading.className = "result-heading";

    const rank = document.createElement("span");
    rank.className = "result-rank";
    rank.textContent = "Result " + result.rank;

    const location = document.createElement("a");
    location.className = "result-location";
    location.textContent = result.file;
    location.href = result.source_url || "#";
    if (result.source_url) {
      location.target = "_blank";
      location.rel = "noopener noreferrer";
    } else {
      location.removeAttribute("href");
    }

    const lines = document.createElement("span");
    lines.className = "result-lines";
    lines.textContent = result.lines + " lines";

    heading.append(rank, location, lines);

    const pre = document.createElement("pre");
    const code = document.createElement("code");
    code.textContent = result.code;
    pre.append(code);

    card.append(heading, pre);
    resultsBox.append(card);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = input.value.trim();
  if (query.length < 2) {
    showMessage("Please enter at least two characters.");
    return;
  }

  button.disabled = true;
  resultsBox.replaceChildren();
  showMessage("Searching your code snippets...");

  try {
    const params = new URLSearchParams({ q: query, limit: "10" });
    const response = await fetch("/api/search?" + params.toString());
    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.detail || "Search could not be completed.");
    }

    renderResults(payload.results);
    showMessage("Found " + payload.count + " result(s) for “" + query + "”.");
  } catch (error) {
    showMessage(error.message || "Could not reach the search service.");
  } finally {
    button.disabled = false;
  }
});

fetch("/api/health")
  .then((response) => response.json())
  .then((health) => {
    corpusInfo.textContent = health.snippets.toLocaleString() + " Python snippets";
    showMessage("Search is ready. Describe the code you want to find.");
  })
  .catch(() => {
    showMessage("Could not connect to the search service. Start the server first.");
  });

