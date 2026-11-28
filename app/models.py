from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Document(BaseModel):
    name: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,79}\.md$")
    content: str = Field(min_length=1, max_length=100_000)

    @field_validator("content")
    @classmethod
    def bounded_utf8(cls, value: str) -> str:
        if not value.strip() or len(value.encode("utf-8")) > 100_000:
            raise ValueError("Provide a nonempty UTF-8 document up to 100 KB")
        return value


class Chunk(BaseModel):
    id: str
    document: str
    text: str
    start: int
    end: int


class Citation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chunk_id: str
    quote: str = Field(min_length=1, max_length=1500)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["answer", "clarify", "handoff"]
    message: str = Field(min_length=1, max_length=4000)
    citations: list[Citation] = Field(max_length=5)


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=3, max_length=2000)
    context: str = Field(default="", max_length=2000)


class TicketRequest(Question):
    request_id: UUID


class Source(Citation):
    url: str
    document: str
    start: int
    end: int


class Reply(BaseModel):
    status: Literal["answer", "clarify", "handoff"]
    message: str
    sources: list[Source]
    trace: list[str]
