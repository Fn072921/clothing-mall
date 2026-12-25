import hashlib
import re
from dataclasses import dataclass

from app.knowledge import KnowledgeDocument

CHUNKER_VERSION = 1
MAX_CHUNK_CHARS = 400
_HEADING = re.compile(r"^##\s+(.+?)\s*#*\s*$")
_SENTENCE_END = re.compile(r"(?<=[。！？!?；;])")


@dataclass(frozen=True)
class GuideChunk:
    id: str
    document_id: str
    title: str
    section: str
    version: str
    text: str
    content_hash: str

    @property
    def embed_text(self) -> str:
        return f"{self.title}\n{self.section}\n{self.text}"


def chunk_documents(documents: tuple[KnowledgeDocument, ...]) -> list[GuideChunk]:
    chunks: list[GuideChunk] = []
    for document in documents:
        for section, text in _sections(document):
            for part in _split_section(text):
                chunk_hash = _sha256(part)
                chunk_id = _sha256(
                    f"{document.id}\0{section}\0{part}"
                )[:32]
                chunks.append(
                    GuideChunk(
                        id=chunk_id,
                        document_id=document.id,
                        title=document.title,
                        section=section,
                        version=document.version,
                        text=part,
                        content_hash=chunk_hash,
                    )
                )
    return chunks


def _sections(document: KnowledgeDocument) -> list[tuple[str, str]]:
    sections: list[tuple[str, list[str]]] = []
    title: str | None = None
    lines: list[str] = []
    for line in document.body.splitlines():
        heading = _HEADING.match(line.strip())
        if heading:
            if title is not None and lines:
                sections.append((title, lines))
            title = heading.group(1).strip()
            lines = []
        elif title is not None:
            lines.append(line)
    if title is not None and lines:
        sections.append((title, lines))
    if not sections:
        return [(document.title, _compact(document.body))]
    result = []
    for section, body_lines in sections:
        text = _compact("\n".join(body_lines))
        if text:
            result.append((section, text))
    return result or [(document.title, _compact(document.body))]


def _split_section(text: str) -> list[str]:
    if len(text) <= MAX_CHUNK_CHARS:
        return [text]
    units: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = _compact(paragraph)
        if not paragraph:
            continue
        if len(paragraph) <= MAX_CHUNK_CHARS:
            units.append(paragraph)
            continue
        for sentence in _SENTENCE_END.split(paragraph):
            sentence = sentence.strip()
            while len(sentence) > MAX_CHUNK_CHARS:
                units.append(sentence[:MAX_CHUNK_CHARS])
                sentence = sentence[MAX_CHUNK_CHARS:].strip()
            if sentence:
                units.append(sentence)
    parts: list[str] = []
    current = ""
    for unit in units:
        candidate = f"{current}\n{unit}" if current else unit
        if len(candidate) <= MAX_CHUNK_CHARS:
            current = candidate
            continue
        if current:
            parts.append(current)
        current = unit
    if current:
        parts.append(current)
    return parts


def _compact(text: str) -> str:
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return "\n".join(line for line in lines if line).strip()


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
