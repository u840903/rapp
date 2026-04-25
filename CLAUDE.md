# CLAUDE.md — packages/rssparser

Rust-backed RSS / Atom / RDF / JSON Feed parser exposed to Python via pyo3 + maturin. Successor to `fastfeedparser`. Vendored into this monorepo as a uv workspace member; consumed today by `services/scraper-enrichment-rss`.

## Layout

- `crates/rssparser-core/` — pure-Rust parser. Format dispatch + per-format parsers (`rss.rs`, `atom.rs`, `rdf.rs`, `json_feed.rs`), shared `model.rs`, `preprocess.rs` (encoding detection), `xml_util.rs`.
- `crates/rssparser-py/` — pyo3 binding. Exposes `parse`, `parse_many`, `Feed`, `Entry`. The pyclasses surface only the most-used getters; everything else is reachable via `to_dict()`.
- `src/rssparser/` — Python shim that re-exports the compiled extension and keeps `__version__` + `FeedParseError` (alias of `ValueError`).
- `tests/` — pytest. `test_rssparser_smoke.py` is the active suite; the legacy `test_encoding.py` / `test_feed_image.py` are skipped pending a port to the new API.

## Commands

```bash
cargo test -p rssparser-core           # Rust unit tests
uv sync --reinstall-package rssparser  # rebuild the wheel after Rust edits
pytest packages/rssparser/tests        # Python smoke tests
```

## Behaviour notes

- `parse(data)` takes **bytes** and dispatches on the first non-whitespace byte / root tag (`rss` → RSS 2.0, `feed` → Atom, `RDF` → RDF/RSS 1.0, `{`/`[` → JSON Feed).
- Parsers tolerate **truncated tails**: a body cut off mid-tag (e.g. caller capped the HTTP response at N bytes) returns whatever entries finished cleanly, instead of raising. Non-feed input still raises `ParseError::NotAFeed` / `ValueError`.
- Dates are normalised to UTC ISO-8601 strings; unparseable dates pass through verbatim.
- `parse_many(blobs)` releases the GIL and parses in parallel via Rayon.

## When editing

- Rust changes don't show up in Python until `uv sync --reinstall-package rssparser` (or `maturin develop` in this dir) rebuilds the extension.
- Adding a getter to a pyclass also requires updating `entry_to_dict` / `feed_to_dict` so `to_dict()` stays consistent.
- The standalone GitHub workflows from the upstream repo were intentionally dropped when this package was vendored — CI runs through the monorepo's pipelines, not packages/rssparser/.github/.
