for (const form of document.querySelectorAll("[data-form-group-demo]")) {
  const feedback = form.querySelector("[data-form-group-feedback]");
  const submitButton = form.querySelector('button[type="submit"]');

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const project = new FormData(form).get("project");
    feedback.textContent = `Settings applied in this preview for ${project}.`;
  });

  form.addEventListener("input", () => {
    feedback.textContent = "";
  });

  form.addEventListener("reset", () => {
    feedback.textContent = "Default settings restored.";
  });

  submitButton.disabled = false;
}
