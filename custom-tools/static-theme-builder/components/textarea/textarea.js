(() => {
  for (const count of document.querySelectorAll("[data-textarea-count]")) {
    const textarea = document.getElementById(count.dataset.textareaCount);
    if (!(textarea instanceof HTMLTextAreaElement) || textarea.maxLength < 0) continue;

    function updateCount() {
      count.textContent = `${textarea.value.length} / ${textarea.maxLength}`;
    }

    updateCount();
    count.hidden = false;
    textarea.addEventListener("input", updateCount);
  }
})();
