(() => {
  const history = document.querySelector("#fts-history");
  const save = document.querySelector("#fts-finalize");
  const status = document.querySelector("#fts-gallery-status");
  let selectionId = save.dataset.activeId;

  document.querySelector("#fts-history-open").addEventListener("click", () => history.showModal());
  document.querySelector("#fts-history-close").addEventListener("click", () => history.close());
  history.addEventListener("change", event => {
    if (!event.target.matches('input[name="saved-selection"]')) return;
    selectionId = event.target.value;
    save.disabled = false;
    status.textContent = "Selection ready to save.";
  });

  save.addEventListener("click", async () => {
    if (!selectionId) return;
    save.disabled = true;
    status.textContent = "Saving selection…";
    try {
      const response = await fetch(save.dataset.url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ selection_id: selectionId }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Could not save the selection.");
      status.textContent = "Selection saved. Return to Codex.";
    } catch (error) {
      status.textContent = error.message;
      save.disabled = false;
    }
  });
})();
