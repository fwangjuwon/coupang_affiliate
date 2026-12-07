from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RawDocument:
    document_name: str
    category: str | None
    content: str


def load_markdown_documents(knowledge_dir: str | Path) -> list[RawDocument]:
    root = Path(knowledge_dir)
    if not root.exists():
        return []

    documents: list[RawDocument] = []
    for path in sorted(root.rglob("*.md")):
        relative_parts = path.relative_to(root).parts
        category = relative_parts[0] if len(relative_parts) > 1 else None
        content = path.read_text(encoding="utf-8").strip()
        if not content:
            continue
        documents.append(RawDocument(document_name=path.name, category=category, content=content))
    return documents
