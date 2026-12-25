import hashlib
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.rag.models import GuideUnavailable

SCHEMA_VERSION = 1
POINTER_NAME = "current.json"
MANIFEST_NAME = "manifest.json"


@dataclass(frozen=True)
class GuideIndexManifest:
    schema_version: int
    version: str
    created_at: str
    collection: str
    chunker_version: int
    chunk_count: int
    document_count: int
    embedding: dict[str, Any]
    sources: dict[str, str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "version": self.version,
            "created_at": self.created_at,
            "collection": self.collection,
            "chunker_version": self.chunker_version,
            "chunk_count": self.chunk_count,
            "document_count": self.document_count,
            "embedding": self.embedding,
            "sources": self.sources,
        }

    @classmethod
    def from_dict(cls, raw: Any) -> "GuideIndexManifest":
        if not isinstance(raw, dict):
            raise GuideUnavailable("索引 manifest 格式不正确")
        try:
            manifest = cls(
                schema_version=int(raw["schema_version"]),
                version=str(raw["version"]),
                created_at=str(raw["created_at"]),
                collection=str(raw["collection"]),
                chunker_version=int(raw["chunker_version"]),
                chunk_count=int(raw["chunk_count"]),
                document_count=int(raw["document_count"]),
                embedding=dict(raw["embedding"]),
                sources={str(k): str(v) for k, v in dict(raw["sources"]).items()},
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise GuideUnavailable("索引 manifest 字段不完整") from exc
        if manifest.schema_version != SCHEMA_VERSION:
            raise GuideUnavailable("索引结构版本与当前服务不兼容")
        if manifest.chunk_count <= 0 or manifest.document_count <= 0:
            raise GuideUnavailable("索引为空")
        return manifest


@dataclass(frozen=True)
class ActiveGuideIndex:
    directory: Path
    manifest: GuideIndexManifest


def activate_index(root: Path, directory: Path) -> ActiveGuideIndex:
    manifest = GuideIndexManifest.from_dict(
        json.loads((directory / MANIFEST_NAME).read_text(encoding="utf-8"))
    )
    if manifest.version != directory.name:
        raise GuideUnavailable("索引目录与 manifest 版本不一致")
    manifest_bytes = (directory / MANIFEST_NAME).read_bytes()
    pointer = {
        "version": directory.name,
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
    }
    root.mkdir(parents=True, exist_ok=True)
    temporary = root / f".{POINTER_NAME}.tmp"
    temporary.write_text(json.dumps(pointer, ensure_ascii=False), encoding="utf-8")
    temporary.replace(root / POINTER_NAME)
    return ActiveGuideIndex(directory=directory, manifest=manifest)


def load_active_index(root: Path) -> ActiveGuideIndex:
    pointer_path = root / POINTER_NAME
    try:
        pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
        version = str(pointer["version"])
        expected_hash = str(pointer["manifest_sha256"])
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise GuideUnavailable("指南索引尚未构建") from exc
    if not version or Path(version).name != version:
        raise GuideUnavailable("指南索引指针无效")
    directory = root / version
    try:
        manifest_bytes = (directory / MANIFEST_NAME).read_bytes()
        raw = json.loads(manifest_bytes.decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise GuideUnavailable("指南索引文件不完整") from exc
    if hashlib.sha256(manifest_bytes).hexdigest() != expected_hash:
        raise GuideUnavailable("指南索引 manifest 校验失败")
    manifest = GuideIndexManifest.from_dict(raw)
    if manifest.version != version:
        raise GuideUnavailable("指南索引目录与 manifest 版本不一致")
    return ActiveGuideIndex(directory=directory, manifest=manifest)


def check_compatible(
    manifest: GuideIndexManifest,
    *,
    embedding: dict[str, Any],
    chunker_version: int,
    source_hashes: dict[str, str],
) -> None:
    if manifest.embedding != embedding:
        raise GuideUnavailable("索引的嵌入模型或编码方式与当前配置不一致")
    if manifest.chunker_version != chunker_version:
        raise GuideUnavailable("索引的分块版本与当前代码不一致")
    if manifest.sources != source_hashes:
        raise GuideUnavailable("指南文件已变化；请重建并重启索引")


def new_version_name(content_digest: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"guides-{content_digest[:12]}-{stamp}-{secrets.token_hex(3)}"
