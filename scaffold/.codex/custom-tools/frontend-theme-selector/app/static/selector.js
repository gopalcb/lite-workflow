(() => {
  const overlay = document.getElementById("fts-overlay");
  const region = document.querySelector("main") || document.body;
  const bar = overlay.querySelector(".fts-bar");
  const dialog = overlay.querySelector("dialog");
  const inspect = overlay.querySelector("#fts-inspect");
  const note = overlay.querySelector("#fts-note");
  const remove = overlay.querySelector("#fts-remove");
  const count = overlay.querySelector("#fts-count");
  const status = overlay.querySelector("#fts-status");
  const submit = bar.querySelector("button");
  const selected = new Map();
  const examples = [
    "[data-component]", ".pui-input", ".pui-badge", ".pui-alert", ".pui-select",
    ".pui-button", ".pui-disclosure", ".pui-pagination", ".pui-skeleton",
    "progress", ".pui-popup", ".pui-toast", "[data-open]", "[data-toast]",
  ].join(",");
  const sectionExamples = "section[id] > *";
  let hovered;
  let focused;
  let active;
  let submitted = false;

  function updateHover(element) {
    if (hovered === element) return;
    hovered?.classList.remove("fts-hovered");
    element?.classList.add("fts-hovered");
    hovered = element;
  }

  function updateFocus(element) {
    if (focused === element) return;
    focused?.classList.remove("fts-focused");
    element?.classList.add("fts-focused");
    focused = element;
  }

  function findExample(target) {
    if (!inspect.checked || submitted || dialog.open || !(target instanceof Element)) return;
    if (!region.contains(target) || overlay.contains(target)) return;
    const example = target.closest(examples) || target.closest(sectionExamples);
    return example && region.contains(example) ? example : undefined;
  }

  function selectorFor(element) {
    const parts = [];
    for (let node = element; node && node !== document.body; node = node.parentElement) {
      if (node.id) {
        const id = "#" + CSS.escape(node.id);
        if (document.querySelectorAll(id).length === 1) return [id, ...parts].join(" > ");
      }
      const tag = CSS.escape(node.localName);
      const peers = [...node.parentElement.children].filter(peer => peer.localName === node.localName);
      parts.unshift(peers.length === 1 ? tag : `${tag}:nth-of-type(${peers.indexOf(node) + 1})`);
    }
    return ["body", ...parts].join(" > ");
  }

  function describe(element) {
    const styling = [...element.classList].find(name => name.startsWith("pui-"));
    const demo = element.hasAttribute("data-open") ? "popup"
      : element.hasAttribute("data-toast") ? "toast" : undefined;
    const component = element.dataset.component || demo || styling?.slice(4) || element.localName;
    const variant = element.dataset.variant || element.dataset.tone || element.dataset.size || element.dataset.shape;
    const label = (
      element.getAttribute("aria-label") || element.querySelector("h2,h3,h4,label")?.textContent
      || element.textContent.trim() || [component, variant].filter(Boolean).join(" · ")
    ).trim().replace(/\s+/g, " ").slice(0, 200);
    const name = [component, variant].filter(Boolean).join(" · ");
    return { component: name, selector: selectorFor(element), label, usage_instruction: "" };
  }

  function openNote(element) {
    const details = describe(element);
    active = { element, details };
    const previous = selected.get(details.selector);
    overlay.querySelector("#fts-element").textContent = details.label
      ? `${details.component} — ${details.label}` : details.component;
    note.value = previous?.details.usage_instruction || "";
    remove.hidden = !previous;
    dialog.returnValue = "";
    dialog.showModal();
    note.focus();
  }

  function setInspection() {
    document.documentElement.classList.toggle("fts-inspecting", inspect.checked && !submitted);
    updateHover(undefined);
    updateFocus(findExample(document.activeElement));
  }

  const addedTabStops = [];
  for (const example of region.querySelectorAll(`${examples},${sectionExamples}`)) {
    if (overlay.contains(example)) continue;
    if (example.tabIndex < 0 && !example.hasAttribute("tabindex") && !example.matches("dialog")) {
      addedTabStops.push(example);
    }
  }

  function syncTabStops() {
    for (const example of addedTabStops) {
      if (inspect.checked && !submitted) example.tabIndex = 0;
      else example.removeAttribute("tabindex");
    }
  }

  function highlight(event) {
    updateHover(findExample(event.target));
  }

  function pick(event) {
    const example = findExample(event.target);
    if (!example) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    openNote(example);
  }

  inspect.addEventListener("change", () => {
    setInspection();
    syncTabStops();
  });
  document.addEventListener("pointerover", highlight);
  document.addEventListener("pointerout", event => updateHover(findExample(event.relatedTarget)));
  document.addEventListener("focusin", event => updateFocus(findExample(event.target)));
  document.addEventListener("focusout", event => updateFocus(findExample(event.relatedTarget)));
  document.addEventListener("click", pick, true);
  document.addEventListener("keydown", event => {
    if (event.key === "Enter" || event.key === " ") pick(event);
  }, true);

  dialog.addEventListener("close", () => {
    if (!active) return;
    const { element, details } = active;
    if (dialog.returnValue === "save") {
      selected.get(details.selector)?.element.classList.remove("fts-picked");
      details.usage_instruction = note.value.trim();
      selected.set(details.selector, { element, details });
      element.classList.add("fts-picked");
    } else if (dialog.returnValue === "remove") {
      selected.get(details.selector)?.element.classList.remove("fts-picked");
      selected.delete(details.selector);
    }
    count.textContent = `${selected.size} selected`;
    active = undefined;
  });

  function showStatus(message) {
    status.textContent = message;
    status.hidden = false;
  }

  bar.addEventListener("submit", async event => {
    event.preventDefault();
    submit.disabled = true;
    submit.textContent = "Submitting…";
    status.hidden = true;
    try {
      const response = await fetch(overlay.dataset.submitUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          elements: [...selected.values()].map(item => item.details),
          other_instruction: overlay.querySelector("#fts-other").value,
          set_default: overlay.querySelector("#fts-default").checked,
        }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Try submitting again.");
      submitted = true;
      submit.textContent = "Submitted";
      for (const input of bar.querySelectorAll("input")) input.disabled = true;
      setInspection();
      syncTabStops();
      window.location.assign(overlay.dataset.galleryUrl);
    } catch (error) {
      showStatus(error.message === "Failed to fetch" ? "Could not reach the selector. Try again in Codex." : error.message);
      submit.textContent = "Submit";
      submit.disabled = false;
    }
  });

  function reserveSpace() {
    const height = bar.getBoundingClientRect().height + 16;
    document.body.style.paddingBottom = `${height}px`;
    document.documentElement.style.scrollPaddingBottom = `${height}px`;
  }

  new ResizeObserver(reserveSpace).observe(bar);
  reserveSpace();
  setInspection();
  syncTabStops();
})();
