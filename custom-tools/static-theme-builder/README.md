# Static theme builder

Build a reusable theme by previewing the app shell and component catalogue and adjusting their appearance.

The builder currently supports a fixed set of design variants. Choose a typeface, light or dark mode, one of three backgrounds, one of five color palettes, and one of five control sizes. Within those presets, adjust layout dimensions, spacing, corner radius, and options like a sticky header or sidebar.

## Run locally

From this directory, with Python and `uv` available, run:

```sh
cd flask-indexing-app
uv run --no-project --with-requirements requirements.txt flask --app app run --host 127.0.0.1 --port 5000
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) and adjust the **Appearance** settings. Choose **Save theme instance** to write a JSON preset under `theme-instance-data/`. Open **Saved themes** to preview it again. The project's Codex theme picker reads presets from its installed builder automatically. To use a builder in another location, set `FRONTEND_THEME_LIBRARY` to that builder directory before starting Codex.
