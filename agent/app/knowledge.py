import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")
_REQUIRED = ("id", "title", "version")


class KnowledgeConfigError(ValueError):
    """A knowledge file is missing or does not follow the expected format."""


@dataclass(frozen=True)
class KnowledgeDocument:
    id: str
    title: str
    version: str
    body: str
    content_hash: str


def load_documents(directory: Path) -> tuple[KnowledgeDocument, ...]:
    if not directory.is_dir():
        raise KnowledgeConfigError(f"knowledge directory not found: {directory}")
    paths = sorted(directory.glob("*.md"))
    if not paths:
        raise KnowledgeConfigError(f"no markdown files in {directory}")
    documents = [_read_document(path) for path in paths]
    seen: set[str] = set()
    for document in documents:
        if document.id in seen:
            raise KnowledgeConfigError(f"duplicate document id: {document.id}")
        seen.add(document.id)
    return tuple(documents)


def load_policies(directory: Path) -> tuple[KnowledgeDocument, ...]:
    policies = load_documents(directory)
    if not policies:
        raise KnowledgeConfigError("at least one store policy is required")
    return policies


def _read_document(path: Path) -> KnowledgeDocument:
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise KnowledgeConfigError(f"cannot read {path.name}: {exc}") from exc
    meta, body = _split_front_matter(raw, path.name)
    missing = [key for key in _REQUIRED if not meta.get(key)]
    if missing:
        raise KnowledgeConfigError(
            f"{path.name} is missing front matter: {', '.join(missing)}"
        )
    if not _ID_RE.fullmatch(meta["id"]):
        raise KnowledgeConfigError(f"{path.name} has an invalid id: {meta['id']}")
    body = body.strip()
    if not body:
        raise KnowledgeConfigError(f"{path.name} has no body")
    return KnowledgeDocument(
        id=meta["id"],
        title=meta["title"],
        version=meta["version"],
        body=body,
        content_hash=_sha256(
            f"{meta['id']}\0{meta['title']}\0{meta['version']}\0{body}"
        ),
    )


def _split_front_matter(raw: str, name: str) -> tuple[dict[str, str], str]:
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise KnowledgeConfigError(f"{name} must start with front matter")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise KnowledgeConfigError(f"{name} front matter is not closed") from None
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        if ":" not in line:
            raise KnowledgeConfigError(f"{name} has an invalid front matter line")
        key, value = line.split(":", 1)
        key = key.strip()
        if key not in _REQUIRED:
            raise KnowledgeConfigError(f"{name} has an unknown front matter key: {key}")
        if key in meta:
            raise KnowledgeConfigError(f"{name} repeats front matter key: {key}")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        meta[key] = value
    return meta, "\n".join(lines[end + 1 :])


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
