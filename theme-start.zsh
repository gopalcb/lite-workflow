# Check project theme setup before opening the interactive Codex CLI.
if [[ -o interactive ]] && (( ! ${+functions[codex]} )); then
  typeset -g _codex_theme_start="${${(%):-%x}:A:h}/hooks/frontend-theme-start.py"
  function codex() {
    if [[ -z "$CODEX_THEME_EARLY_CHECKED" ]] && python3 "$_codex_theme_start" --shell "$@"; then
      CODEX_THEME_EARLY_CHECKED=1 command codex "$@"
    else
      command codex "$@"
    fi
  }
fi
