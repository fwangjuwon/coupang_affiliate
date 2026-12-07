from pydantic import BaseModel


class KnowledgeChunkResult(BaseModel):
    document: str
    category: str | None = None
    chunk: str
    score: float
