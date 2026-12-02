for (const button of document.querySelectorAll("[data-table-sort]")) {
  button.addEventListener("click", () => {
    const heading = button.closest("th");
    const body = heading.closest("table").tBodies[0];
    const ascending = heading.getAttribute("aria-sort") !== "ascending";
    const rows = [...body.rows].sort((first, second) =>
      first.cells[0].textContent.localeCompare(second.cells[0].textContent));
    if (!ascending) rows.reverse();
    body.append(...rows);
    heading.setAttribute("aria-sort", ascending ? "ascending" : "descending");
  });
}
