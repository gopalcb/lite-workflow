# Codex development workflow scaffold

From a project's root directory, run `codex-init` in the terminal. It copies the files in `scaffold/` and starts the project with a clean work-history index.

If an existing file differs, the command lists it and waits for a choice. Choose **yes** to overwrite the listed files, **skip** to install only missing files, or press **Enter** to cancel. Identical files are skipped.

The command uses Python 3.9 or newer. To run it without the `~/bin/codex-init` link, invoke this folder's `codex-init` executable by its full path from the project root.
