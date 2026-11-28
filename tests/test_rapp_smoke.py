import rapp

SIMPLE_RSS = b"""<?xml version="1.0"?>
<rss version="2.0">
    <channel>
        <title>Example</title>
    </channel>
</rss>"""


def test_parse_returns_feed():
    feed = rapp.parse(SIMPLE_RSS)
    assert isinstance(feed, rapp.Feed)


def test_title_extracted():
    feed = rapp.parse(SIMPLE_RSS)
    assert feed.title == "Example"


def test_entries_empty_when_no_items():
    feed = rapp.parse(SIMPLE_RSS)
    assert list(feed.entries) == []


def test_to_dict_has_expected_feed_keys():
    feed = rapp.parse(SIMPLE_RSS).to_dict()
    assert feed["feed"]["title"] == "Example"
    assert feed["entries"] == []
    assert set(feed.keys()) == {"feed", "entries"}
    expected_feed_keys = {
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
    assert set(feed["feed"].keys()) == expected_feed_keys


def test_parse_non_feed_raises():
    import pytest

    with pytest.raises(ValueError):
        rapp.parse(b"<html><body>not a feed</body></html>")

    with pytest.raises(ValueError):
        rapp.parse(b'{"foo": 1}')
