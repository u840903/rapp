from rssparser._rssparser import Entry, Feed, parse, parse_many

__all__ = ["Entry", "Feed", "FeedParseError", "parse", "parse_many"]
__version__ = "1.0.0a0"

FeedParseError = ValueError
