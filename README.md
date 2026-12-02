# Codex development workflow scaffold

From a project's root directory, run `codex-init`. It clones the latest scaffold from this repository into a temporary directory and installs the files from `scaffold/` in the project. A new project starts with a clean work-history index.

If an existing file differs, the command lists it and waits for a choice. Choose **yes** to overwrite the listed files, **skip** to install only missing files, or press **Enter** to cancel. Identical files are skipped.

The command requires Python 3.9 or newer, Git, and authenticated access to this private GitHub repository. To run it without the `~/bin/codex-init` link, invoke the executable by its full path from the project root.

The annotated tag `december-2026` marks the original scaffold. The initializer installs the latest version from the repository's default branch.
