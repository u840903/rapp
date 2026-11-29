import pytest

import rapp

SIMPLE_RSS = b"""<?xml version="1.0"?>
<rss version="2.0">
    <channel>
        <title>Example</title>
        <item><title>First</title><guid>1</guid></item>
    </channel>
</rss>"""


def test_parse_returns_feed_and_entries():
    feed = rapp.parse(SIMPLE_RSS)
    assert isinstance(feed, rapp.Feed)
    assert feed.title == "Example"
    assert len(feed.entries) == 1
    assert isinstance(feed.entries[0], rapp.Entry)
    assert feed.entries[0].title == "First"


def test_to_dict_shape():
    d = rapp.parse(SIMPLE_RSS).to_dict()
    assert set(d) == {"feed", "entries"}
    assert set(d["feed"]) == {
        "title",
        "link",
        "links",
        "description",
        "language",
        "generator",
        "updated",
        "id",
        "image",
        "icon",
        "logo",
        "itunes_image",
        "authors",
        "categories",
    }
    assert set(d["entries"][0]) == {
        "title",
        "link",
        "links",
        "description",
        "content",
        "published",
        "updated",
        "id",
        "itunes_image",
        "itunes_duration",
        "itunes_episode",
        "itunes_season",
        "itunes_episode_type",
        "authors",
        "categories",
        "enclosures",
        "media",
    }


def test_entry_to_dict_matches_feed_to_dict():
    feed = rapp.parse(SIMPLE_RSS)
    assert feed.entries[0].to_dict() == feed.to_dict()["entries"][0]


def test_parse_many_keeps_input_order():
    blobs = [SIMPLE_RSS.replace(b"Example", f"Feed {i}".encode()) for i in range(50)]
    feeds = rapp.parse_many(blobs)
    assert [f.title for f in feeds] == [f"Feed {i}" for i in range(50)]


def test_parse_many_raises_on_a_bad_feed():
    with pytest.raises(rapp.FeedParseError):
        rapp.parse_many([SIMPLE_RSS, b"<html><body>no</body></html>"])


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"<html><body>not a feed</body></html>",
        b"<!DOCTYPE html><html><body>not a feed</body></html>",
        b'{"foo": 1}',
        b"<urlset/>",
    ],
)
def test_non_feeds_raise(data):
    with pytest.raises(rapp.FeedParseError):
        rapp.parse(data)


def test_feed_parse_error_is_value_error():
    assert issubclass(rapp.FeedParseError, ValueError)


def test_version():
    assert isinstance(rapp.__version__, str)
