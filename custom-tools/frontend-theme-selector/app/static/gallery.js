const gallery = document.getElementById("themes");

if (gallery) {
  const save = document.getElementById("save");
  const status = document.getElementById("save-status");
  const link = document.getElementById("indexing-link");
  const choices = [...gallery.querySelectorAll("[data-select]")];
  let selected;

  for (const button of choices) {
    button.addEventListener("click", () => {
      selected = button.dataset.select;
      for (const choice of choices) {
        const active = choice === button;
        choice.setAttribute("aria-pressed", String(active));
        choice.classList.toggle("db-button--primary", active);
        choice.textContent = active ? "Selected" : "Select";
      }
      status.textContent = "";
      save.disabled = false;
    });
  }

  save.addEventListener("click", async () => {
    const tab = window.open("about:blank", "_blank");
    if (tab) tab.opener = null;
    save.disabled = true;
    for (const choice of choices) choice.disabled = true;
    status.textContent = "Starting indexing…";
    try {
      const response = await fetch(gallery.dataset.saveUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ theme_id: selected })
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error);
      link.href = result.url;
      link.hidden = false;
      if (tab && !tab.closed) tab.location.replace(link.href);
      status.textContent = "Indexing started.";
    } catch (error) {
      if (tab && !tab.closed) tab.close();
      status.textContent = error.message || "Could not start indexing. Try again.";
      save.disabled = false;
      for (const choice of choices) choice.disabled = false;
    }
  });
}
