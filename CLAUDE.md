# CLAUDE.md

rapp is a Rust feed parser (RSS, Atom, RDF, JSON Feed) exposed to Python with pyo3 and maturin. It started as a fork of Kagi's fastfeedparser and is now its own code; the test and benchmark feeds still come from there.

## Layout

- `crates/rapp-core/`: the parser, pure Rust. `lib.rs` detects the format and dispatches to `rss.rs`, `atom.rs`, `rdf.rs` or `json_feed.rs`; `model.rs` holds the output types, `preprocess.rs` encoding detection and malformed-XML repair, `date.rs` date normalising, `xml_util.rs` shared helpers.
- `crates/rapp-py/`: the pyo3 bindings. `Feed` and `Entry` expose the common fields as getters; everything else is in `to_dict()`.
- `src/rapp/`: the Python package. `__init__.py` re-exports the extension and defines `__version__` (read from the installed package metadata) and `FeedParseError` (= `ValueError`); `_rapp.pyi` is the type stub.
- `tests/`: `test_api.py` (public API), `test_behaviour.py` (broken real-world input), `test_snapshots.py` (every feed in `tests/feeds/` against its expected JSON).
- `benchmark/`: `benchmark.py` and its 200-feed corpus.

## Commands

```bash
cargo test                       # Rust tests
pip install -e . pytest          # rebuild the extension after Rust edits
pytest                           # Python tests
cargo fmt && cargo clippy --all-targets -- -D warnings
ruff check . && ruff format .
python benchmark/benchmark.py    # needs feedparser and fastfeedparser for the comparison
```

## Behaviour

- `parse(data)` takes bytes only; rapp never fetches.
- Parsers stop at the first reader error and return the entries already complete, so truncated downloads still give results. Input that isn't a feed raises `ValueError`.
- Dates come out as UTC ISO 8601; a date that can't be parsed passes through as written.
- `parse_many` releases the GIL and parses with Rayon; one failing feed makes the whole call raise.

## When editing

- A new field needs the model (`model.rs`), the parser, `entry_to_dict` / `feed_to_dict` in `rapp-py`, the stub in `_rapp.pyi`, the key list in `tests/test_api.py`, and the snapshots (delete the affected `.json` files in `tests/feeds/` and rerun pytest to regenerate them, then review the diff).
- Every fix for a feed seen in the wild gets a test in `tests/test_behaviour.py` and, where it fits, a line in the README's "What it copes with" table.
- The version lives only in `Cargo.toml` (`[workspace.package]`); maturin passes it to the Python package. The extension is built against the stable ABI (abi3, Python 3.10+), so there is one wheel per platform.
- Releases: publishing a GitHub release runs `.github/workflows/release.yml`, which builds and tests the wheels and uploads them to PyPI by trusted publishing (environment `pypi`). Running it by hand builds without uploading.
- CI (`.github/workflows/ci.yml`) runs fmt, clippy, ruff and cargo test, then builds and runs pytest on Linux with Python 3.10 and 3.14.
