from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class KnowledgeSource:
    """An exact guide excerpt supplied to the model during one turn."""

    id: str
    document_id: str
    title: str
    section: str
    version: str
    excerpt: str

    def as_dict(self) -> dict[str, str]:
        return {
            "id": self.id,
            "document_id": self.document_id,
            "title": self.title,
            "section": self.section,
            "version": self.version,
            "excerpt": self.excerpt,
        }


class GuideUnavailable(Exception):
    """Guide retrieval is not configured or cannot serve a request."""


class GuideSearch(Protocol):
    async def search(
        self, query: str, limit: int | None = None
    ) -> list[KnowledgeSource]: ...
