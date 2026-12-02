const indexing = document.getElementById("indexing");
const heading = document.getElementById("indexing-heading");
const progress = document.getElementById("progress");
const status = document.getElementById("indexing-status");
const retry = document.getElementById("retry");
const result = document.getElementById("index-result");

const log = document.getElementById("indexing-log");
const entries = document.getElementById("indexing-log-entries");

function updateLog(events) {
  const following = log.scrollHeight - log.scrollTop - log.clientHeight < 8;
  const newItems = document.createDocumentFragment();
  for (const event of events.slice(entries.childElementCount)) {
    const item = document.createElement("li");
    const time = document.createElement("time");
    time.textContent = event.time;
    item.append(time, document.createTextNode(event.message));
    newItems.append(item);
  }
  entries.append(newItems);
  if (following) {
    queueMicrotask(() => { log.scrollTop = log.scrollHeight; });
  }
}


async function refresh() {
  try {
    const response = await fetch(indexing.dataset.statusUrl);
    if (!response.ok) throw new Error();
    const state = await response.json();
    const title = `Indexing ${heading.dataset.themeName} (Local model: ${state.model_name || "Unavailable"})`;
    if (heading.textContent !== title) {
      heading.textContent = title;
      document.title = title;
    }
    progress.value = state.completed;
    updateLog(state.logs || []);
    if (state.status === "submitted") {
      status.textContent = `Indexed ${state.total} components.`;
      result.hidden = false;
      return;
    }
    if (state.status === "failed") {
      status.textContent = state.error;
      retry.disabled = false;
      retry.hidden = false;
      return;
    }
    status.textContent = state.current
      ? `${state.completed} of ${state.total} components indexed · ${state.current}`
      : "Preparing components…";
    setTimeout(refresh, 1000);
  } catch {
    status.textContent = "The selector session is unavailable. Reopen the selector to try again.";
  }
}

retry.addEventListener("click", async () => {
  retry.disabled = true;
  try {
    const response = await fetch(indexing.dataset.saveUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ theme_id: indexing.dataset.themeId })
    });
    if (!response.ok) throw new Error();
    retry.hidden = true;
    entries.replaceChildren();
    await refresh();
  } catch {
    status.textContent = "Could not restart indexing. Try again.";
    retry.disabled = false;
  }
});

refresh();
