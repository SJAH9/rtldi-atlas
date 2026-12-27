# RTLDI Atlas Handoff Notes

Last updated for release `v2026.8.9` on `main`.

## v2026.8.9 — International print editions

Approved by Sid J.A. Hubbard on 27 December 2026. The publication portal offers the complete English, French and Spanish PDFs and a single English web edition with external translation tools. The preceding English, Eurozone and numerical records are preserved byte-for-byte. The new PDF files are copies of the approved translation proofs. See `docs/releases/v2026.8.9.md` for checksums and release links.

## Web App Frame

- The eight existing web Atlas pages now enter `outputs/html-atlas/app.html`, a
  thin persistent header/footer frame. Original documents remain in an iframe;
  duplicate chrome is hidden, not deleted. `?plain=1` opens the original view.
- Fullscreen survives navigation, source-page links, country deep links, and
  browser history. Print and Eurozone PDF links open outside the frame.
- Includes manifest, install-event handling, normal/maskable/touch icons,
  same-scope network-first service worker, and offline fallback. External
  dependencies and unvisited views may still require connectivity.
- Source: `src/web_app/`; installer: `python -m src.generate_web_app`. The HTML
  build calls the installer. No Atlas data or print artifacts are recalculated.
- Ten unit tests pass. `scripts/check_web_app.py` verifies desktop/mobile,
  day/night, 320-pixel layout, fullscreen continuity, history, map rendering,
  193-country rows, manifest, service worker, cached offline access, and the
  install-control event path. Actual OS installation remains browser-controlled.
- Lucide icons are vendored with their license. No third-party script was added
  to the frame; existing Atlas CDN dependencies are unchanged.

## v2026.8.8: Published Eurozone Data Correction

Published: https://github.com/SJAH9/rtldi-atlas/releases/tag/v2026.8.8

Both public PDF downloads were fetched and their SHA-256 hashes matched the
approved local artifacts. The Eurozone QR destination was verified by decoding
its image, inspecting the PDF link annotations, and downloading the target.
The complete print Atlas has 290 pages; the standalone Eurozone report has 29.
GitHub Actions publication run: `38819818380` (success).

The headline update is the print Eurozone report's use of the World Bank's
euro-denominated national GDP data, as originally intended, rather than the
global USD baselines. See `docs/releases/v2026.8.8.md` for the release description.
The global model coefficient and scores stay unchanged; the Eurozone report
uses matching-year population and retains source metadata. No change to the
web Atlas is included. The Eurozone QR gateway targets the standalone PDF asset
at the version-specific `v2026.8.8` release URL. Publish both the complete Atlas
and standalone Eurozone PDF as release assets. The credential is a generic
Keychain item with service `github`, account `sjah9`; do not print or commit its
secret. SSH works with `~/.ssh/id_ed25519_github_sjah9` and `IdentitiesOnly=yes`.
The release workflow `.github/workflows/release-2026-8-8.yml` checks
both approved PDF hashes, uploads them to a draft release, and then publishes
it using GitHub's scoped workflow token. This makes the printed version-specific
QR destination available without requiring local Keychain secret access.
The workflow also triggers when its own file changes on main; it refuses to
replace an already-public release. Tag `v2026.8.8` is published and must not move.

## v2026.8.7 Work

- Rebuilt the complete print Atlas as a 290-page, five-part A4 publication.
- Added continuous folios, PDF outlines, metadata, print-safe margins, and recto/verso section alignment.
- Converted full-page web/source QR gateways into section title pages.
- Added compact QR symbols beside every visible print URL.
- Added publication record, rights, citation, authorship, production disclosure, source ownership, expanded glossary, credits, and colophon.
- Added the causal-projection/outer-enclosure page with whistleblower protection as the worked example.
- Integrated the 29-page Eurozone module into the common design and sequence.
- Verified 193 nation profiles, 290 total pages, all URL-to-QR annotations, strict PDF parsing, Ghostscript rendering, and tests.
- Release notes: `docs/releases/v2026.8.7.md`.

## v2026.8.6 Work

- Corrected the executable crosswalk so levers 3, 4, 6, and 7 use distinct V-Dem signals: `v2clkill`, `v2xcl_acjst`, `v2x_clphy`, and `v2clrspct`.
- Unified component breakdown and aggregate score generation in `src/build_atlas.py`; the master table and national JSON now derive from the same nine records.
- Verified the old representation was exactly equivalent to seven unique signals with preserved two-ninths weights for the two repeated pairs; maximum score delta `0.0`.
- Corrected 65 national RTLP scores and recalculated the population-weighted regression to eta `0.356`, operationally `0.36` under the unchanged 25% cap.
- Updated the bounded global capital-exclusion estimate from `$15.87T` to `$19.29T`.
- Regenerated all print, web, map, linked-data, Eurozone, spreadsheet, and component outputs. The complete ebook remains 278 pages.
- Added `tests/test_lever_pipeline.py` to enforce distinct fields and exact nine-record score aggregation.
- Release notes: `docs/releases/v2026.8.6.md`.

## v2026.8.4 Work

- Added `src/atlas_evidence.py` as the shared executable crosswalk, regression, and provenance layer.
- Added generated web pages: `levers.html`, `regression.html`, `vdem.html`, and `world_bank.html`.
- Mirrored those evidence sections in print before the glossary.
- Ebook order is front, regions, 193 nation profiles, 27-page Eurozone report, evidence/data pages, then glossary and credits; total is 278 pages.
- Published scores identify V-Dem Full+Others v15 with 2024 observations. The current update workflow targets v16; exact historical replication is limited because the raw v15 checksum is not committed.
- Corrected regression yields eta=0.356 (n=187, robust p=0.0177, weighted R2=0.242); the operational coefficient is 0.36 and remains bounded by the 25% cap.
- Release `v2026.8.4` should attach only `outputs/atlas/RTLDI_ATLAS_2026_ebook.pdf`.

## Prior Published Git State

- Branch: `main`
- Remote: `origin/main`
- Previous release commit: `bb90b15 Release v2026.8.3 cohesive atlas design`
- Previous release tag: `v2026.8.3`
- Tag pushed: yes
- Branch pushed: yes

Untracked local scratch files intentionally not committed:

- `exported.md`
- `outputs/atlas/rtl_di_atlas_un_region_eta_review_2026.csv`
- `outputs/atlas/rtl_di_atlas_un_region_eta_review_2026.xlsx`
- `src/generate_region_eta_review_atlas.py`

## Release Documentation

README now includes direct deployed links:

- HTML Atlas: `https://sjah9.github.io/rtldi-atlas/outputs/html-atlas/`
- Interactive Map: `https://sjah9.github.io/rtldi-atlas/outputs/html-atlas/global_interactive.html`
- Full Data View: `https://sjah9.github.io/rtldi-atlas/outputs/html-atlas/full_data.html`

Release notes are in:

- `docs/releases/v2026.8.3.md`

Important caveat: the GitHub Release page itself was not created from this environment because `gh` is not installed and no GitHub token is available. The annotated tag and release notes are pushed and ready for manual GitHub release creation.

## Web Frame Redesign (October 2026)

- A Sources link in the bottom navigation opens the existing sources page and
  its contextual links to Levers, Regression, V-Dem, and World Bank. No additional
  Sources menu is introduced. Overview, Map, Full Data, and About remain at top.
- Shared theme tokens now unify the wrapper and embedded pages; Overview replaces
  Global Overview as the page title. The original introduction remains in the
  expandable About this index section.
- Compact header/footer retain visible navigation where it fits. Both switch to
  expandable menus at narrow widths and on small touch screens in fullscreen.
- Fullscreen preserves iframe state, navigation history, and scroll position.
- The rotation control is removed; the existing sidereal timing and interaction
  pause/resume behavior remain unchanged.
- Source assets live in `src/web_app`; install them with
  `python -m src.generate_web_app`. Service-worker shell cache is v2.
- Eleven unit tests passed. Chromium and Microsoft Edge browser checks passed
  navigation, fullscreen continuity, deep links, data rows, map rendering,
  manifest, service worker, cached offline access, mobile menus, and install UI.
- Generated map figure fragments and embedded country data were compared with
  the preceding commit and are unchanged. No print PDFs or research data changed.
- The current print release remains v2026.8.8; older release instructions below
  are historical, not pending work.

## Recent Work Completed

- Cohesive design pass across print atlas, HTML atlas, Full Data View, interactive map, choropleths, and RDF export.
- Print nation pages redesigned with:
  - stronger country identity header
  - RTLP score badge
  - nine-lever status strip
  - cleaner metric cards
  - refreshed country map styling
- Choropleths updated with:
  - shared RTLDI atlas R scale
  - softer ocean/land context
  - graticules
  - clearer coastline/country boundary hierarchy
  - small-state locator layer and notes
- Full Data View updated so:
  - `RTLP` is the second column
  - country names link to `global_interactive.html?country=ISO3`
  - table styling matches the broader atlas design language
- Interactive map supports:
  - `?country=ISO3`
  - `?iso3=ISO3`
  - `#ISO3`
- RDF/XML linked open data export remains generated at:
  - `outputs/html-atlas/rtldi_atlas_2026.rdf`

## Verification Already Run

Commands run successfully:

```bash
python3 -m src.generate_enclosure_map
python3 -m src.generate_atlas_ebook
python3 -m src.generate_html_atlas
python3 -m py_compile src/map_geometry.py src/generate_enclosure_map.py src/generate_html_atlas.py src/generate_atlas_ebook.py src/generate_rdf_atlas.py
```

Verified outputs:

- Full ebook: `237` pages.
- Nation profiles PDF: `194` pages.
- Full Data View: `193` rows.
- Full Data View: `193` country links.
- RDF/XML: `193` `qb:Observation` records.
- Page 8 global total remains `$15.87T`.

Visual spot checks:

- Global choropleth after new map styling.
- Regional SVG previews for Caribbean, Micronesia, and Western Europe.
- Print nation pages for Afghanistan and Albania.

## Suggested Next Steps

1. Create the GitHub Release page for tag `v2026.8.3`.
2. Paste `docs/releases/v2026.8.3.md` into the release body.
3. Attach `outputs/atlas/RTLDI_ATLAS_2026_ebook.pdf`.
4. If continuing design work, preserve the single canonical generation path:
   - `src.generate_atlas_ebook.prepare_atlas_data()`
   - `src.generate_atlas_ebook`
   - `src.generate_html_atlas`
   - `src.generate_enclosure_map`
