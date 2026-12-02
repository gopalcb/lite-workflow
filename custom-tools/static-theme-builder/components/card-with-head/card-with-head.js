for (const card of document.querySelectorAll("[data-header-card]")) {
  const pin = card.querySelector("[data-card-pin]");
  const detailsButton = card.querySelector("[data-card-details]");
  const details = document.getElementById(detailsButton.getAttribute("aria-controls"));

  pin.addEventListener("click", () => {
    const pinned = pin.getAttribute("aria-pressed") !== "true";
    pin.setAttribute("aria-pressed", String(pinned));
  });

  detailsButton.addEventListener("click", () => {
    const open = details.hidden;
    details.hidden = !open;
    detailsButton.setAttribute("aria-expanded", String(open));
  });
}
