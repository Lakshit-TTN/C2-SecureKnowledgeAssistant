"""Parse Markdown documents with front matter and split them into sections."""

import re
from dataclasses import asdict, dataclass
from pathlib import Path

import yaml

FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
H2 = re.compile(r"^## +(.+?)\s*$")
H3 = re.compile(r"^### +(.+?)\s*$")
NUMBERED = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+(.*)$")

REQUIRED_FIELDS = ("title", "doc_id", "team", "date", "version")


@dataclass
class Section:
    """One retrievable unit of a document, with the metadata every citation needs."""

    chunk_id: str
    doc_id: str
    title: str
    team: str
    date: str
    version: str
    section_id: str
    section_title: str
    chapter: str  # heading of the enclosing `##` chapter
    text: str

    def citation(self) -> str:
        label = f"{self.section_id} {self.section_title}".strip()
        if self.section_id.replace(".", "").isdigit():
            return f"{self.title}, section {label}"
        return f"{self.title}, {self.section_title}"

    def to_dict(self) -> dict:
        return asdict(self)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _split_heading(heading: str) -> tuple[str, str]:
    """'5.3 Working from Another Location' -> ('5.3', 'Working from ...'); plain -> (slug, text)."""
    match = NUMBERED.match(heading)
    if match:
        return match.group(1), match.group(2).strip()
    return _slug(heading), heading.strip()


def version_key(version: str) -> tuple[int, ...]:
    return tuple(int(p) for p in re.findall(r"\d+", str(version))) or (0,)


def parse_document(path: Path) -> tuple[dict, str]:
    raw = path.read_text(encoding="utf-8")
    match = FRONT_MATTER.match(raw)
    if not match:
        raise ValueError(f"{path.name}: missing front matter")
    meta = yaml.safe_load(match.group(1)) or {}
    missing = [f for f in REQUIRED_FIELDS if f not in meta]
    if missing:
        raise ValueError(f"{path.name}: missing front matter fields {missing}")
    meta = {k: str(v) for k, v in meta.items()}
    meta["team"] = meta["team"].strip().lower()
    return meta, raw[match.end():]


def split_sections(meta: dict, body: str, granularity: str = "subsection") -> list[Section]:
    """Split a document body into sections.

    granularity="subsection": `###` sections (or `##` when a chapter has none).
    granularity="chapter": whole `##` chapters.
    """
    chapters: list[dict] = []
    current: dict | None = None
    current_sub: dict | None = None

    for line in body.splitlines():
        h2, h3 = H2.match(line), H3.match(line)
        if h2:
            sid, stitle = _split_heading(h2.group(1))
            current = {"id": sid, "title": stitle, "heading": h2.group(1).strip(),
                       "lines": [], "subs": []}
            chapters.append(current)
            current_sub = None
        elif h3 and current is not None:
            sid, stitle = _split_heading(h3.group(1))
            current_sub = {"id": sid, "title": stitle, "lines": []}
            current["subs"].append(current_sub)
        elif current is not None:
            (current_sub["lines"] if current_sub else current["lines"]).append(line)

    sections: list[Section] = []

    def make(sid: str, stitle: str, chapter: str, text: str) -> None:
        text = text.strip()
        if not text:
            return
        sections.append(Section(
            chunk_id=f"{meta['doc_id']}::{sid}",
            doc_id=meta["doc_id"], title=meta["title"], team=meta["team"],
            date=meta["date"], version=meta["version"],
            section_id=sid, section_title=stitle, chapter=chapter, text=text,
        ))

    for ch in chapters:
        intro = "\n".join(ch["lines"]).strip()
        if granularity == "chapter" or not ch["subs"]:
            parts = [intro] + [f"### {s['id']} {s['title']}\n" + "\n".join(s["lines"]).strip()
                               for s in ch["subs"]]
            make(ch["id"], ch["title"], ch["heading"], "\n\n".join(p for p in parts if p))
        else:
            make(ch["id"], ch["title"], ch["heading"], intro)
            for sub in ch["subs"]:
                make(sub["id"], sub["title"], ch["heading"], "\n".join(sub["lines"]))
    return sections


def load_corpus(docs_dir: Path, granularity: str = "subsection") -> tuple[list[Section], list[dict]]:
    """Load every document, keep only the latest version of each doc_id.

    Returns (sections, skipped) where `skipped` lists superseded versions.
    """
    parsed = []
    for path in sorted(docs_dir.glob("*.md")):
        meta, body = parse_document(path)
        parsed.append((path, meta, body))

    latest: dict[str, tuple[int, ...]] = {}
    for _, meta, _ in parsed:
        key = version_key(meta["version"])
        if key > latest.get(meta["doc_id"], ()):
            latest[meta["doc_id"]] = key

    sections: list[Section] = []
    skipped: list[dict] = []
    for path, meta, body in parsed:
        if version_key(meta["version"]) != latest[meta["doc_id"]]:
            skipped.append({"file": path.name, "doc_id": meta["doc_id"], "version": meta["version"]})
            continue
        sections.extend(split_sections(meta, body, granularity))
    return sections, skipped
