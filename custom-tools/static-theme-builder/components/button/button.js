for (const demo of document.querySelectorAll("[data-button-demo]")) {
  const feedback = demo.querySelector("[data-button-feedback]");

  for (const button of demo.querySelectorAll("[data-button-result]")) {
    button.addEventListener("click", () => {
      feedback.textContent = button.dataset.buttonResult;
    });
  }
}
