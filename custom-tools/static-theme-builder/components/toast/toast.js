for (const demo of document.querySelectorAll(".db-toast-demo")) {
  const show = demo.querySelector("[data-toast-show]");
  const position = demo.querySelector("[data-toast-position]");
  const toast = demo.querySelector(".db-toast");
  const message = toast.querySelector("[role='status']");
  position.addEventListener("change", () => { toast.dataset.position = position.value; });
  show.addEventListener("click", () => {
    toast.dataset.position = position.value;
    toast.showPopover();
    message.textContent = "Your preview is ready to share.";
  });
  demo.querySelector("[data-toast-dismiss]").addEventListener("click", () => {
    message.textContent = "";
    toast.hidePopover();
    show.focus({ preventScroll: true });
  });
}
