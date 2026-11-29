# Changelog

All notable changes to rapp are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-11-29

First public release.

### Added

- `rapp.parse(bytes)` for RSS 2.0, Atom 1.0, RDF / RSS 1.0 and JSON Feed
  1.0 / 1.1, detected from the content.
- `rapp.parse_many(list[bytes])`, which parses a batch in parallel outside the
  GIL.
- `Feed` and `Entry` objects with attributes for the common fields and
  `to_dict()` for all of them: links, authors, categories, enclosures, Media
  RSS, the feed image, `itunes_image` and `itunes_duration`.
- Type stubs, with `TypedDict`s for the `to_dict()` output.
- Encoding detection: BOMs, the XML declaration, and UTF-8 fallback, also for
  feeds that declare the wrong encoding.
- Repairs for malformed XML: doubled declarations, unquoted attributes (inside
  tags only), HTML entities, unescaped HTML inside text elements, and unclosed
  tags in Atom XHTML content.
- Truncated feeds return the entries that were complete before the cut.
- `24:00` times roll over to the next day.
- The feed image in RDF feeds, where `<image>` sits beside `<channel>`.
- A benchmark against fastfeedparser and feedparser on 200 real-world feeds.

[Unreleased]: https://github.com/u840903/rapp/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/u840903/rapp/releases/tag/v0.1.0
