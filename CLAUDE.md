# CLAUDE.md — rapp

Rust-backed RSS / Atom / RDF / JSON Feed parser exposed to Python via pyo3 + maturin. Successor to `fastfeedparser`.

## Layout

- `crates/rapp-core/` — pure-Rust parser. Format dispatch + per-format parsers (`rss.rs`, `atom.rs`, `rdf.rs`, `json_feed.rs`), shared `model.rs`, `preprocess.rs` (encoding detection), `xml_util.rs`.
- `crates/rapp-py/` — pyo3 binding. Exposes `parse`, `parse_many`, `Feed`, `Entry`. The pyclasses surface only the most-used getters; everything else is reachable via `to_dict()`.
- `src/rapp/` — Python shim that re-exports the compiled extension and keeps `__version__` + `FeedParseError` (alias of `ValueError`).
- `tests/` — pytest. `test_rapp_smoke.py` is the active suite; the legacy `test_encoding.py` / `test_feed_image.py` are skipped pending a port to the new API.

## Commands

```bash
cargo test -p rapp-core           # Rust unit tests
maturin develop                   # rebuild the extension after Rust edits
pytest                            # Python tests
```

## Behaviour notes

- `parse(data)` takes **bytes** and dispatches on the first non-whitespace byte / root tag (`rss` → RSS 2.0, `feed` → Atom, `RDF` → RDF/RSS 1.0, `{`/`[` → JSON Feed).
- Parsers tolerate **truncated tails**: a body cut off mid-tag (e.g. caller capped the HTTP response at N bytes) returns whatever entries finished cleanly, instead of raising. Non-feed input still raises `ParseError::NotAFeed` / `ValueError`.
- Dates are normalised to UTC ISO-8601 strings; unparseable dates pass through verbatim.
- `parse_many(blobs)` releases the GIL and parses in parallel via Rayon.

## When editing

- Rust changes don't show up in Python until `maturin develop` (or `pip install -e .`) rebuilds the extension.
- Adding a getter to a pyclass also requires updating `entry_to_dict` / `feed_to_dict` so `to_dict()` stays consistent.
- CI lives in `.github/workflows/ci.yml`: `cargo test`, then a maturin build and `pytest` on Python 3.10 and 3.14.
