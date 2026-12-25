# Promise Oluwatosin Grace — Chemistry & Materials Science Research Portfolio

![OSS Club · Winter ’27](./oss-club-light.svg)

A zero-dependency static site: a research notebook, seventeen interactive
physics and materials-science simulations, a solar-materials learning log,
and a downloadable CV.

**Live:** <https://drdanielgrace.github.io/promise-grace/>

## What's inside

- `index.html` — cover and research question
- `notebook.html` — fourteen dated notebook entries with handwritten scans
- `simulations.html` / `instrument.html` — the seventeen interactive
  instruments (nucleation, crystal growth, diffraction, and more), each a
  plain JavaScript simulation with no framework
- `research.html` — five research areas and the work behind each
- `guide.html`, `contents.html`, `about.html`, `archive.html`, `cv.html`,
  `schools.html`
- `mission-planner-website/` — the solar-materials mission planner subsite
- `assets/promise-grace-research-cv.pdf` — downloadable research CV
- `search-index.json` — the site-search index, generated from the markup by
  `build-search.py`

## Local preview

```bash
python3 -m http.server 8000
```

Then open <http://localhost:8000>.

## Verify the site

Integrity and smoke checks (local links, DOMAIN.md relative-path rule, CV
PDF, search index, `node --check` on every script):

```bash
python3 scripts/verify_site.py
```

## Rebuild the search index

Run after changing any page that carries indexed content:

```bash
python3 build-search.py
```

## Deployment

Deployed to GitHub Pages via `.github/workflows/pages.yml` (Actions-based
pipeline — the legacy builder was unreliable on this repo). A `verify` job
runs `scripts/verify_site.py` first; `deploy` only proceeds when it passes.

**Important invariant:** every asset path is relative — nothing begins with
`/`. This is what lets the site move cleanly between the github.io project
URL and a future custom domain. See `DOMAIN.md` for the full move guide.
