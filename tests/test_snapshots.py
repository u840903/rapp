"""Snapshot tests: every feed in tests/feeds/ against the JSON next to it.

A feed `name.xml` is compared with `name.json`; a JSON Feed `name.json` with
`name.expected.json`. To add a case, drop a feed into tests/feeds/ and run
pytest: the expected file is written on the first run and the test skips.
Check the generated file, then commit both.
"""

import json
from pathlib import Path

import pytest

import rapp

FEEDS_DIR = Path(__file__).parent / "feeds"

# Feeds without a snapshot on purpose, tested in test_behaviour.py instead.
NO_SNAPSHOT = {"osm-pl.xml"}


def _cases() -> list[tuple[Path, Path]]:
    cases = []
    for feed in sorted(FEEDS_DIR.iterdir()):
        if feed.name in NO_SNAPSHOT or feed.name.endswith(".expected.json"):
            continue
        if feed.suffix == ".xml":
            cases.append((feed, feed.with_suffix(".json")))
        elif feed.suffix == ".json" and not feed.with_suffix(".xml").exists():
            cases.append((feed, feed.with_suffix(".expected.json")))
    return cases


@pytest.mark.parametrize(("feed_path", "expected_path"), _cases(), ids=lambda p: p.name)
def test_snapshot(feed_path: Path, expected_path: Path):
    parsed = rapp.parse(feed_path.read_bytes()).to_dict()

    if not expected_path.exists():
        expected_path.write_text(
            json.dumps(parsed, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        pytest.skip(f"wrote {expected_path.name}; check it and rerun")

    assert parsed == json.loads(expected_path.read_text(encoding="utf-8"))
