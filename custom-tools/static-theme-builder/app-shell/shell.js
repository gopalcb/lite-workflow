(() => {
  const layout = document.querySelector(".db-shell-layout");
  if (!layout) return;

  const compact = window.matchMedia("(max-width: 960px)");
  const panels = Array.from(document.querySelectorAll("[data-shell-toggle]"), (toggle) => ({
    toggle,
    panel: document.getElementById(toggle.getAttribute("aria-controls")),
    side: toggle.dataset.shellToggle,
  })).filter(({ panel, side }) => panel && (side === "left" || side === "right"));

  function setOpen({ toggle, panel, side }, open) {
    if (!open && panel.contains(document.activeElement)) toggle.focus();
    toggle.setAttribute("aria-expanded", String(open));
    panel.inert = !open;
    layout.setAttribute(`data-shell-${side}`, open ? "open" : "closed");
  }

  function updateLayout() {
    for (const entry of panels) setOpen(entry, !compact.matches);
  }

  for (const entry of panels) {
    entry.toggle.hidden = false;
    entry.toggle.addEventListener("click", () => {
      setOpen(entry, entry.toggle.getAttribute("aria-expanded") !== "true");
    });
  }
  compact.addEventListener("change", updateLayout);
  updateLayout();

  const header = document.querySelector(".db-shell-header");
  const nav = document.getElementById("shell-left");
  const heightHint = document.getElementById("hint-header-height");
  const layoutObserver = new ResizeObserver(() => {
    const height = Math.round(header.getBoundingClientRect().height);
    if (heightHint) heightHint.textContent = `Current: ${height} px`;
    document.body.style.setProperty("--rendered-header-height", `${height}px`);
    if (nav) {
      const navHeight = Math.round(nav.getBoundingClientRect().height);
      document.body.style.setProperty("--rendered-nav-height", `${navHeight}px`);
    }
  });
  layoutObserver.observe(header);
  if (nav) layoutObserver.observe(nav);

  const links = [...layout.querySelectorAll('.db-shell-nav a[href^="#"]')];
  const menu = [...document.querySelectorAll('.db-shell-menu a[href^="#"]')];

  function updateCurrentLink() {
    const hash = window.location.hash;
    const target = document.getElementById(hash.slice(1));
    const section = target?.closest(".db-catalog-group")?.querySelector("h2[id]");
    const current = section ? `#${section.id}` : hash || menu[0]?.hash;
    for (const link of menu) {
      if (link.hash === current) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    }
    for (const link of links) {
      if (link.hash === window.location.hash) {
        link.setAttribute("aria-current", "location");
      } else {
        link.removeAttribute("aria-current");
      }
    }
  }

  window.addEventListener("hashchange", updateCurrentLink);
  updateCurrentLink();
})();
