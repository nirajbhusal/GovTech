# Contributing to GovTech Nepal

Thank you for helping. This project is open source and community run.

## What this project is

- `index.html`: landing page.
- `directory/`: the Nepal Government Directory (data, page, scripts).
- `extension/`: privacy policy of the browser extension.
- `scripts/`: build scripts.

## Before you start

1. Read `directory/README.md` and `directory/scripts/METHOD.md`.
2. Read `directory/README.md` section "One card for every office" for the data rules.
3. Open an issue first for big changes.

## Set up

- Python 3.10 or newer.
- Optional: `pip install fonttools brotli` (only for `scripts/build_extension_privacy.py`).

## Build and check

```
python3 directory/scripts/merge.py
python3 directory/scripts/build.py
python3 scripts/build_landing.py
python3 -m http.server 8000
```

Open http://localhost:8000 and check your change.

## Rules for data changes

- Copy contacts only from the office's own website or from an official list that opened.
- Do not fill gaps from memory, cached copies or third-party directories.
- If a value could not be read, leave it empty and mark it.
- Add an `evidence` string in `data/research/*.json`.
- List any difference from an official list in `data/changes.json`.

## Pull requests

- Keep changes small and focused.
- Describe what changed and why.
- Link the issue.
- Do not commit build output you did not regenerate.
- Do not add personal data or secrets.

## Code style

- Python: follow the existing style, keep functions small, add a short docstring.
- HTML/CSS/JS: match the existing design tokens and naming.

## Reporting a mistake in the directory

Open an issue with the office name and the page on the office's own site that shows the current contact. See `directory/README.md` "Corrections".
" instructions">
Contributing guide for humans and agents.