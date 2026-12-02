(() => {
  const settings = document.getElementById("theme-settings");
  const controls = [...settings.querySelectorAll("select, input:not([data-instance-text])")];
  const instanceText = [...settings.querySelectorAll("[data-instance-text]")];
  const save = settings.querySelector('button[type="submit"]');
  const status = document.getElementById("theme-status");
  const savedDialog = document.getElementById("saved-theme-dialog");
  const openSaved = document.getElementById("open-saved-themes");
  const list = document.getElementById("saved-themes");
  const empty = document.getElementById("saved-theme-empty");
  const template = document.getElementById("saved-theme-template");
  const datetime = new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });

  function labelFor(field, value) {
    return [...settings.elements[field].options].find(option => option.value === value)?.label;
  }

  function detailsFor(selection) {
    return ["palette", "mode", "background", "font"].map(field => labelFor(field, selection[field])).join(" · ");
  }

  function readSelection() {
    return Object.fromEntries(controls.map(control => [
      control.name,
      control.type === "checkbox" ? control.checked :
        control.type === "number" ? control.valueAsNumber : control.value,
    ]));
  }

  function applyTheme() {
    const selection = readSelection();
    const url = new URL(window.location.href);
    for (const control of controls) {
      if (!control.validity.valid) continue;
      const { name } = control;
      const value = selection[name];
      if (control.type === "number") {
        const property = `--setting-${name}`;
        if (value === 0 && ["control-height", "control-width"].includes(name)) {
          document.body.style.removeProperty(property);
        } else {
          document.body.style.setProperty(property, `${value}${name === "body-width" ? "%" : "px"}`);
        }
      }
      document.body.setAttribute(`data-${name}`, value);
      url.searchParams.set(name, value);
    }
    window.history.replaceState(window.history.state, "", url);
  }

  function showStatus(message, error = false) {
    status.toggleAttribute("data-error", error);
    status.textContent = message;
  }

  function formatTime(element) {
    const date = new Date(element.dateTime);
    if (!Number.isNaN(date.getTime())) element.textContent = datetime.format(date);
  }

  for (const time of list.querySelectorAll("time")) formatTime(time);

  const controlHeight = settings.elements["control-height"];
  settings.addEventListener("input", event => {
    if (event.target.hasAttribute("data-instance-text")) return;
    const height = controlHeight.valueAsNumber;
    controlHeight.setCustomValidity(height > 0 && height < 24 ? "Enter 0 or at least 24 px." : "");
    showStatus("");
    applyTheme();
  });

  settings.addEventListener("submit", async event => {
    event.preventDefault();
    if (save.disabled) return;
    const selection = readSelection();
    for (const field of instanceText) selection[field.name] = field.value.trim();
    save.disabled = true;
    save.setAttribute("aria-busy", "true");
    showStatus("Saving theme…");

    try {
      const response = await fetch(settings.action, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(selection),
      });
      const instance = await response.json();
      if (!response.ok) {
        showStatus(instance.error || "The theme instance could not be saved. Try again.", true);
        return;
      }

      const item = template.content.cloneNode(true);
      item.querySelector("a").href = instance.preview_url;
      item.querySelector("strong").textContent = instance.name || labelFor("palette", instance.palette);
      const description = item.querySelector(".db-catalog-instance-description");
      description.textContent = instance.description;
      description.hidden = !instance.description;
      item.querySelector("span").textContent = detailsFor(instance);
      const time = item.querySelector("time");
      time.dateTime = instance.created_at;
      formatTime(time);
      list.prepend(item);
      empty.hidden = true;
      showStatus("Theme instance saved.");
    } catch {
      showStatus("The theme instance could not be saved. Try again.", true);
    } finally {
      save.disabled = false;
      save.removeAttribute("aria-busy");
    }
  });

  const avatar = document.getElementById("avatar-toggle");
  const avatarOptions = document.getElementById("avatar-options");

  function setAvatarOpen(open) {
    avatarOptions.hidden = !open;
    avatar.setAttribute("aria-expanded", String(open));
  }

  avatar.addEventListener("click", () => setAvatarOpen(avatarOptions.hidden));
  avatar.parentElement.addEventListener("keydown", event => {
    if (event.key !== "Escape" || avatarOptions.hidden) return;
    setAvatarOpen(false);
    avatar.focus();
  });
  avatar.parentElement.addEventListener("focusout", event => {
    if (!avatar.parentElement.contains(event.relatedTarget)) setAvatarOpen(false);
  });
  document.addEventListener("click", event => {
    if (!avatar.parentElement.contains(event.target)) setAvatarOpen(false);
  });
  avatarOptions.addEventListener("click", event => {
    if (!event.target.closest("a, button")) return;
    setAvatarOpen(false);
    avatar.focus({ preventScroll: true });
    if (event.target.closest("[data-avatar-saved]")) savedDialog.showModal();
  });
  avatar.hidden = false;

  openSaved.addEventListener("click", () => savedDialog.showModal());
  openSaved.hidden = false;
  save.hidden = false;
})();
