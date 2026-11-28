"""Fast, forgiving RSS, Atom, RDF and JSON Feed parser, written in Rust.

>>> import rapp
>>> feed = rapp.parse(data)  # bytes in, Feed out
>>> feed.title, [e.title for e in feed.entries]
"""

from rapp._rapp import Entry, Feed, parse, parse_many

__all__ = ["Entry", "Feed", "FeedParseError", "parse", "parse_many"]
__version__ = "1.0.0a0"

#: Raised for input that is not a feed rapp can read. Same class as ValueError.
FeedParseError = ValueError
