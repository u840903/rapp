from typing import TypedDict

class Link(TypedDict):
    href: str
    rel: str | None
    type: str | None
    title: str | None

class Person(TypedDict):
    name: str | None
    email: str | None
    link: str | None

class Category(TypedDict):
    term: str
    scheme: str | None
    label: str | None

class Enclosure(TypedDict):
    url: str
    length: int | None
    type: str | None

class Media(TypedDict):
    url: str
    type: str | None
    medium: str | None
    width: int | None
    height: int | None
    duration: int | None
    title: str | None
    description: str | None
    thumbnail: str | None

class Image(TypedDict):
    url: str
    title: str | None
    link: str | None
    width: int | None
    height: int | None

class FeedDict(TypedDict):
    title: str | None
    link: str | None
    links: list[Link]
    description: str | None
    language: str | None
    generator: str | None
    updated: str | None
    id: str | None
    image: Image | None
    icon: str | None
    logo: str | None
    itunes_image: str | None
    authors: list[Person]
    categories: list[Category]

class EntryDict(TypedDict):
    title: str | None
    link: str | None
    links: list[Link]
    description: str | None
    content: str | None
    published: str | None
    updated: str | None
    id: str | None
    itunes_image: str | None
    itunes_duration: str | None
    itunes_episode: int | None
    itunes_season: int | None
    itunes_episode_type: str | None
    authors: list[Person]
    categories: list[Category]
    enclosures: list[Enclosure]
    media: list[Media]

class ParsedDict(TypedDict):
    feed: FeedDict
    entries: list[EntryDict]

class Entry:
    @property
    def title(self) -> str | None: ...
    @property
    def link(self) -> str | None: ...
    @property
    def description(self) -> str | None: ...
    @property
    def content(self) -> str | None: ...
    @property
    def published(self) -> str | None: ...
    @property
    def updated(self) -> str | None: ...
    @property
    def id(self) -> str | None: ...
    def to_dict(self) -> EntryDict: ...

class Feed:
    @property
    def title(self) -> str | None: ...
    @property
    def link(self) -> str | None: ...
    @property
    def description(self) -> str | None: ...
    @property
    def language(self) -> str | None: ...
    @property
    def generator(self) -> str | None: ...
    @property
    def updated(self) -> str | None: ...
    @property
    def id(self) -> str | None: ...
    @property
    def icon(self) -> str | None: ...
    @property
    def logo(self) -> str | None: ...
    @property
    def entries(self) -> list[Entry]: ...
    def to_dict(self) -> ParsedDict: ...

def parse(data: bytes) -> Feed: ...
def parse_many(blobs: list[bytes]) -> list[Feed]: ...
