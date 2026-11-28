"""Time rapp against other Python feed parsers on the bundled corpus.

    pip install . feedparser fastfeedparser
    python benchmark/benchmark.py

The corpus in benchmark/feeds/ is 200 real-world RSS, Atom and RDF feeds,
taken from fastfeedparser's benchmark set. Parsers that are not installed are
skipped. Each parser runs --runs times over the whole corpus; the fastest run
is reported.
"""

import argparse
import os
import platform
import time
from pathlib import Path

FEEDS_DIR = Path(__file__).parent / "feeds"


def load_corpus() -> list[bytes]:
    return [p.read_bytes() for p in sorted(FEEDS_DIR.iterdir()) if p.is_file()]


def parsers():
    import rapp

    yield "rapp.parse", lambda blobs: [len(rapp.parse(b).entries) for b in blobs]
    yield (
        "rapp.parse_many",
        lambda blobs: [len(f.entries) for f in rapp.parse_many(blobs)],
    )
    try:
        import fastfeedparser

        yield (
            "fastfeedparser",
            lambda blobs: [len(fastfeedparser.parse(b).entries) for b in blobs],
        )
    except ImportError:
        pass
    try:
        import feedparser

        yield (
            "feedparser",
            lambda blobs: [len(feedparser.parse(b).entries) for b in blobs],
        )
    except ImportError:
        pass


def best_time(fn, blobs, runs: int) -> tuple[float, int]:
    best = float("inf")
    entries = 0
    for _ in range(runs):
        start = time.perf_counter()
        counts = fn(blobs)
        best = min(best, time.perf_counter() - start)
        entries = sum(counts)
    return best, entries


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=5, help="runs per parser")
    args = ap.parse_args()

    blobs = load_corpus()
    size_mb = sum(map(len, blobs)) / 1e6
    print(f"{len(blobs)} feeds, {size_mb:.0f} MB")
    print(
        f"{platform.platform()}, {platform.machine()}, {os.cpu_count()} CPUs, "
        f"Python {platform.python_version()}\n"
    )

    results = []
    for name, fn in parsers():
        # feedparser is slow; one run is plenty to rank it.
        runs = 1 if name == "feedparser" else args.runs
        seconds, entries = best_time(fn, blobs, runs)
        results.append((name, seconds, entries))

    slowest = max(s for _, s, _ in results)
    print(f"{'parser':<18}{'entries':>8}{'time':>10}{'feeds/s':>10}{'speedup':>9}")
    for name, seconds, entries in results:
        print(
            f"{name:<18}{entries:>8}{seconds * 1000:>8.0f}ms"
            f"{len(blobs) / seconds:>10.0f}{slowest / seconds:>8.0f}x"
        )


if __name__ == "__main__":
    main()
