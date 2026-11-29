"""How rapp handles the feeds that break parsers in the wild."""

from pathlib import Path

import rapp

ITUNES = "http://www.itunes.com/dtds/podcast-1.0.dtd"


def rss(items: str, channel: str = "") -> bytes:
    return (
        '<?xml version="1.0" encoding="utf-8"?>'
        f'<rss version="2.0" xmlns:itunes="{ITUNES}" '
        'xmlns:content="http://purl.org/rss/1.0/modules/content/">'
        f"<channel><title>Show</title>{channel}{items}</channel></rss>"
    ).encode()


def item(**fields: str) -> str:
    return "<item>" + "".join(f"<{k}>{v}</{k}>" for k, v in fields.items()) + "</item>"


# Encodings


def test_declared_latin1():
    data = (
        b'<?xml version="1.0" encoding="iso-8859-1"?>'
        b'<rss version="2.0"><channel><title>caf\xe9</title>'
        b"<item><title>caf\xe9</title></item></channel></rss>"
    )
    feed = rapp.parse(data)
    assert feed.title == "café"
    assert feed.entries[0].title == "café"


def test_utf8_declared_as_latin1():
    data = (
        '<?xml version="1.0" encoding="iso-8859-1"?>'
        '<rss version="2.0"><channel><title>café</title></channel></rss>'
    ).encode()
    assert rapp.parse(data).title == "café"


def test_invalid_utf8_is_decoded_lossily():
    data = rss("").replace(b"<title>Show</title>", b"<title>Caf\xe9 ok</title>")
    assert rapp.parse(data).title == "Caf� ok"


# Text


def test_html_entities_in_text():
    feed = rapp.parse(rss(item(title="Rock&nbsp;&rsquo;n roll", guid="a")))
    assert feed.entries[0].title == "Rock ’n roll"


def test_inline_markup_in_description_is_kept():
    feed = rapp.parse(rss(item(description="Intro <b>bold</b> tail", guid="a")))
    assert feed.entries[0].description == "Intro <b>bold</b> tail"


def test_malformed_document_text_is_not_rewritten():
    # An unquoted attribute makes the document malformed and triggers the
    # repair pass; it must only touch attributes inside tags.
    data = rss(
        "<item><title>Why E=mc2 matters</title><guid>a</guid>"
        "<link href=x>l</link></item>"
    )
    assert rapp.parse(data).entries[0].title == "Why E=mc2 matters"


# Structure


def test_truncated_feed_keeps_complete_entries():
    data = rss("".join(item(title=f"Ep {i}", guid=str(i)) for i in range(5)))
    cut = data[: data.rindex(b"<item>") + 20]
    assert [e.title for e in rapp.parse(cut).entries] == [f"Ep {i}" for i in range(4)]


def test_truncated_mid_cdata_real_feed():
    data = (Path(__file__).parent / "feeds" / "osm-pl.xml").read_bytes()
    feed = rapp.parse(data)
    assert feed.title
    assert feed.entries


def test_atom_unclosed_xhtml_tag_keeps_following_entries():
    data = (
        b'<feed xmlns="http://www.w3.org/2005/Atom"><title>A</title>'
        b'<entry><title>One</title><id>1</id><content type="xhtml">'
        b'<div xmlns="http://www.w3.org/1999/xhtml">a<br>b</div></content></entry>'
        b"<entry><title>Two</title><id>2</id></entry></feed>"
    )
    assert [e.title for e in rapp.parse(data).entries] == ["One", "Two"]


# Dates


def test_dates_are_utc_iso8601():
    feed = rapp.parse(rss(item(guid="a", pubDate="Mon, 02 Jan 2006 15:04:05 +0200")))
    assert feed.entries[0].published == "2006-01-02T13:04:05+00:00"


def test_hour_24_rolls_over_to_the_next_day():
    feed = rapp.parse(rss(item(guid="a", pubDate="2024-09-26T24:00:00Z")))
    assert feed.entries[0].published == "2024-09-27T00:00:00+00:00"


# Images


def test_rss_image():
    data = rss(
        "",
        "<image><url>https://example.com/logo.png</url><title>Logo</title>"
        "<link>https://example.com</link></image>",
    )
    image = rapp.parse(data).to_dict()["feed"]["image"]
    assert image["url"] == "https://example.com/logo.png"
    assert image["title"] == "Logo"
    assert image["link"] == "https://example.com"


def test_rss_image_without_url_is_dropped():
    data = rss("", "<image><url></url><title>Logo</title></image>")
    assert rapp.parse(data).to_dict()["feed"]["image"] is None


def test_rdf_image_beside_channel():
    data = b"""<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
        xmlns="http://purl.org/rss/1.0/">
        <channel><title>RDF</title></channel>
        <image><url>https://example.com/rdf.png</url><title>Logo</title></image>
        <item><title>One</title></item>
    </rdf:RDF>"""
    image = rapp.parse(data).to_dict()["feed"]["image"]
    assert image["url"] == "https://example.com/rdf.png"
    assert image["title"] == "Logo"


def test_atom_icon_and_logo():
    data = b"""<feed xmlns="http://www.w3.org/2005/Atom"><title>A</title>
        <icon>https://example.com/favicon.ico</icon>
        <logo>https://example.com/banner.png</logo></feed>"""
    feed = rapp.parse(data)
    assert feed.icon == "https://example.com/favicon.ico"
    assert feed.logo == "https://example.com/banner.png"


# Podcasts


def test_itunes_fields_and_enclosures():
    data = rss(
        '<item><title>Ep</title><guid>a</guid><itunes:image href="https://x/ep.jpg"/>'
        "<itunes:duration>01:02:03</itunes:duration>"
        '<enclosure url="https://x/a.mp3" length="10" type="audio/mpeg"/></item>',
        '<language>sv-se</language><itunes:image href="https://x/show.jpg"/>',
    )
    d = rapp.parse(data).to_dict()
    assert d["feed"]["language"] == "sv-se"
    assert d["feed"]["itunes_image"] == "https://x/show.jpg"
    entry = d["entries"][0]
    assert entry["itunes_image"] == "https://x/ep.jpg"
    assert entry["itunes_duration"] == "01:02:03"
    assert entry["enclosures"] == [
        {"url": "https://x/a.mp3", "length": 10, "type": "audio/mpeg"}
    ]


def test_itunes_episode_markers():
    data = rss(
        "<item><guid>a</guid><itunes:episode> 12 </itunes:episode>"
        "<itunes:season>3</itunes:season>"
        "<itunes:episodeType>Trailer</itunes:episodeType></item>"
        "<item><guid>b</guid><itunes:episode>twelve</itunes:episode></item>"
    )
    a, b = rapp.parse(data).to_dict()["entries"]
    assert (a["itunes_episode"], a["itunes_season"]) == (12, 3)
    assert a["itunes_episode_type"] == "trailer"
    assert b["itunes_episode"] is None
    assert b["itunes_season"] is None
    assert b["itunes_episode_type"] is None


def test_categories_content_and_media():
    data = b"""<rss version="2.0"
        xmlns:content="http://purl.org/rss/1.0/modules/content/"
        xmlns:media="http://search.yahoo.com/mrss/"><channel><title>T</title>
        <category>feed-tag</category>
        <item><title>I</title><description>Summary</description>
        <content:encoded><![CDATA[<p>Body</p>]]></content:encoded>
        <category>entry-tag</category>
        <media:content url="https://example.com/image.jpg" type="image/jpeg"/>
        </item></channel></rss>"""
    d = rapp.parse(data).to_dict()
    assert [c["term"] for c in d["feed"]["categories"]] == ["feed-tag"]
    entry = d["entries"][0]
    assert entry["content"] == "<p>Body</p>"
    assert [c["term"] for c in entry["categories"]] == ["entry-tag"]
    assert entry["media"][0]["url"] == "https://example.com/image.jpg"
