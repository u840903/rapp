"""Fast, forgiving RSS, Atom, RDF and JSON Feed parser, written in Rust.

>>> import rapp
>>> feed = rapp.parse(data)  # bytes in, Feed out
>>> feed.title, [e.title for e in feed.entries]
"""

from importlib.metadata import version

from rapp._rapp import Entry, Feed, parse, parse_many

__all__ = ["Entry", "Feed", "FeedParseError", "parse", "parse_many"]
__version__ = version("rapp")

#: Raised for input that is not a feed rapp can read. Same class as ValueError.
FeedParseError = ValueError
