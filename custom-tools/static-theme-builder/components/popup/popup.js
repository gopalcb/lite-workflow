for (const trigger of document.querySelectorAll("[data-open-dialog]")) {
  const dialog = document.getElementById(trigger.dataset.openDialog);
  const demo = trigger.closest(".db-dialog-demo");
  const result = demo.querySelector("[data-dialog-result]");
  const size = demo.querySelector("[data-dialog-size]");
  const headerRule = demo.querySelector("[data-dialog-header-rule]");
  const footerRule = demo.querySelector("[data-dialog-footer-rule]");
  trigger.addEventListener("click", () => {
    dialog.dataset.size = size.value;
    dialog.toggleAttribute("data-header-rule", headerRule.checked);
    dialog.toggleAttribute("data-footer-rule", footerRule.checked);
    dialog.returnValue = "";
    result.textContent = "";
    dialog.showModal();
  });
  dialog.addEventListener("close", () => {
    if (dialog.returnValue === "publish") result.textContent = "Preview published.";
  });
}
