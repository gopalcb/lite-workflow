# /// script
# requires-python = "==3.13.*"
# dependencies = ["mcp>=1,<2"]
# ///

"""Serve a Tk clarification form over MCP stdio."""

import tkinter as tk

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("user_form")

@mcp.tool()
def ask_user(questions: list[str]) -> dict[str, str]:
    """Opens a simple popup form to ask the user clarifying questions."""
    answers: dict[str, str] = {}
    root = tk.Tk()
    root.title("Clarification Needed")
    root.attributes("-topmost", True)

    entries: list[tuple[str, tk.Entry]] = []
    for q in questions:
        tk.Label(root, text=q, anchor="w", justify="left", wraplength=400).pack(
            fill="x", padx=12, pady=(10, 2)
        )
        entry = tk.Entry(root, width=55)
        entry.pack(fill="x", padx=12, pady=(0, 6))
        entries.append((q, entry))

    if entries:
        entries[0][1].focus()

    def submit() -> None:
        for q, entry in entries:
            answers[q] = entry.get().strip()
        root.destroy()

    tk.Button(root, text="Submit", command=submit).pack(pady=12)
    root.bind("<Return>", lambda _: submit())
    root.mainloop()
    return answers

if __name__ == "__main__":
    mcp.run()
