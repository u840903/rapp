// Parsers build Feed/Entry from Default and fill fields as they are read, and
// read loops stop on a reader error as well as on Eof (truncated tails).
#![allow(clippy::field_reassign_with_default, clippy::while_let_loop)]

mod atom;
mod date;
mod error;
mod json_feed;
mod model;
mod preprocess;
mod rdf;
mod rss;
mod xml_util;

pub use error::ParseError;
pub use model::*;

use quick_xml::events::Event;
use quick_xml::reader::Reader;

use xml_util::local_name;

pub fn parse(data: &[u8]) -> Result<Feed, ParseError> {
    match first_non_whitespace(data) {
        Some(b'<') | Some(0xFF) | Some(0xFE) | Some(0xEF) => {
            let cleaned = preprocess::prepare(data)?;
            dispatch_xml(&cleaned)
        }
        Some(b'{') | Some(b'[') => json_feed::parse(data),
        _ => Err(ParseError::NotAFeed),
    }
}

fn first_non_whitespace(data: &[u8]) -> Option<u8> {
    // Return first meaningful byte for dispatch. UTF-16/UTF-8 BOMs go through preprocess.
    if data.starts_with(&[0xFF, 0xFE]) || data.starts_with(&[0xFE, 0xFF]) {
        return Some(0xFF);
    }
    if data.starts_with(&[0xEF, 0xBB, 0xBF]) {
        return data
            .iter()
            .skip(3)
            .copied()
            .find(|b| !b.is_ascii_whitespace());
    }
    data.iter().copied().find(|b| !b.is_ascii_whitespace())
}

fn dispatch_xml(data: &[u8]) -> Result<Feed, ParseError> {
    let root = peek_root_tag(data);
    match root.as_deref() {
        Some(b"rss") => rss::parse(data),
        Some(b"feed") => atom::parse(data),
        Some(b"RDF") => rdf::parse(data),
        _ => Err(ParseError::NotAFeed),
    }
}

fn peek_root_tag(data: &[u8]) -> Option<Vec<u8>> {
    let mut reader = Reader::from_reader(data);
    {
        let cfg = reader.config_mut();
        cfg.trim_text(true);
        cfg.check_end_names = false;
        cfg.allow_unmatched_ends = true;
    }
    let mut buf = Vec::new();
    for _ in 0..8 {
        match reader.read_event_into(&mut buf).ok()? {
            Event::Start(e) | Event::Empty(e) => {
                return Some(local_name(e.name().as_ref()).to_vec());
            }
            Event::Eof => return None,
            _ => {}
        }
        buf.clear();
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dispatches_rss() {
        let xml =
            br#"<?xml version="1.0"?><rss version="2.0"><channel><title>X</title></channel></rss>"#;
        assert_eq!(parse(xml).unwrap().title.as_deref(), Some("X"));
    }

    #[test]
    fn dispatches_atom() {
        let xml = br#"<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><title>X</title></feed>"#;
        assert_eq!(parse(xml).unwrap().title.as_deref(), Some("X"));
    }

    #[test]
    fn dispatches_rdf() {
        let xml = br#"<?xml version="1.0"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns="http://purl.org/rss/1.0/">
  <channel><title>X</title></channel>
</rdf:RDF>"#;
        assert_eq!(parse(xml).unwrap().title.as_deref(), Some("X"));
    }

    #[test]
    fn dispatches_json_feed() {
        let data = br#"{"version":"https://jsonfeed.org/version/1.1","title":"Hello","items":[]}"#;
        assert_eq!(parse(data).unwrap().title.as_deref(), Some("Hello"));
    }

    #[test]
    fn empty_document_errors() {
        let _ = parse(b"").unwrap_err();
    }

    #[test]
    fn non_feed_json_errors() {
        let _ = parse(br#"{"foo":1}"#).unwrap_err();
    }

    #[test]
    fn rss_recovers_from_truncated_tail() {
        // Body cut off mid-tag (HTTP body byte cap, ulimited streams,
        // OOM-defensive truncation in the caller). We want the entries
        // already parsed before the cut, not a hard failure.
        let xml = br#"<?xml version="1.0"?>
<rss version="2.0"><channel>
  <title>Example</title>
  <item><title>Episode 1</title></item>
  <item><title>Episode 2</title></item>
  <item><title>Episode 3</title><descripti"#;
        let feed = parse(xml).unwrap();
        assert_eq!(feed.title.as_deref(), Some("Example"));
        // Items 1 and 2 should be there; item 3 was cut mid-tag.
        let titles: Vec<_> = feed.entries.iter().map(|e| e.title.as_deref()).collect();
        assert!(titles.contains(&Some("Episode 1")));
        assert!(titles.contains(&Some("Episode 2")));
    }

    #[test]
    fn stray_latin1_byte_in_utf8_feed_keeps_text() {
        let xml = b"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\
<rss><channel><item><title>Caf\xe9</title></item><item><title>ok</title></item></channel></rss>";
        let feed = parse(xml).unwrap();
        let titles: Vec<_> = feed.entries.iter().map(|e| e.title.as_deref()).collect();
        assert_eq!(titles, vec![Some("Caf\u{FFFD}"), Some("ok")]);
    }

    #[test]
    fn atom_recovers_from_truncated_tail() {
        let xml = br#"<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Atom Example</title>
  <entry><title>Post 1</title></entry>
  <entry><title>Post 2</title><su"#;
        let feed = parse(xml).unwrap();
        assert_eq!(feed.title.as_deref(), Some("Atom Example"));
        let titles: Vec<_> = feed.entries.iter().map(|e| e.title.as_deref()).collect();
        assert!(titles.contains(&Some("Post 1")));
    }

    #[test]
    fn rss_itunes_image_and_duration() {
        let xml = br#"<?xml version="1.0"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"><channel>
  <title>Show</title>
  <itunes:image href="https://img.example/show.jpg"/>
  <item>
    <title>Episode 1</title>
    <itunes:image href="https://img.example/ep1.jpg"></itunes:image>
    <itunes:duration>1:00</itunes:duration>
    <itunes:episode>7</itunes:episode>
    <itunes:season>2</itunes:season>
    <itunes:episodeType>bonus</itunes:episodeType>
  </item>
  <item><title>Episode 2</title></item>
</channel></rss>"#;
        let feed = parse(xml).unwrap();
        assert_eq!(
            feed.itunes_image.as_deref(),
            Some("https://img.example/show.jpg")
        );
        assert!(feed.image.is_none());
        let e = &feed.entries[0];
        assert_eq!(
            e.itunes_image.as_deref(),
            Some("https://img.example/ep1.jpg")
        );
        assert_eq!(e.itunes_duration.as_deref(), Some("1:00"));
        assert_eq!((e.itunes_episode, e.itunes_season), (Some(7), Some(2)));
        assert_eq!(e.itunes_episode_type.as_deref(), Some("bonus"));
        assert_eq!(feed.entries[1].itunes_image, None);
        assert_eq!(feed.entries[1].itunes_duration, None);
        assert_eq!(feed.entries[1].itunes_episode, None);
    }
}
