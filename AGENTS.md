# Agent guide

Brazilian Portuguese verb conjugation practice app. Read [docs/DESIGN.md](docs/DESIGN.md) before changing data, answers, filters or vocabulary: it holds the product decisions and data rules.

## Stack

- Plain HTML, CSS and JavaScript (`index.html`, `app.js`, `style.css`); no framework, no Node toolchain.
- Data is JSON under `src/Model/`. Python scripts turn it into JS.
- `public/` holds the manifest, icons and the service worker (network-first, so deploys are picked up without cache busting).

## Commands

```sh
python3 scripts/validate.py       # check data against DESIGN.md rules; run after any data change
python3 scripts/generate-data.py  # write data.js for local development with the root index.html
python3 scripts/build.py          # write dist/index.html (single inlined file) + public assets
python3 -m http.server -d dist 8642  # preview the build
```

`data.js` and `dist/` are generated and gitignored. Cloudflare Pages runs `build.py` and serves `dist/`.

## Testing JavaScript

Node isn't installed. To exercise `app.js` logic, concatenate a small DOM stub, `data.js`, `app.js` and test code into one file and run it with macOS's JavaScriptCore:

```sh
/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc test.js
```

Use `print()` for output. For UI changes, build and check in a browser.

## Conventions

- JSON data files: 2-space indent, non-ASCII characters written literally (`ensure_ascii=False`), no trailing newline. `validate.py` checks this; write files with `json.dumps(data, ensure_ascii=False, indent=2)`.
- Bulk data edits: write a script that changes the JSON, then run `validate.py`, rather than hand-editing many files.
- Minimal comments; only explain a non-obvious why.
- Commit directly to `main`; there is no review process outside working sessions. Push only when asked.
