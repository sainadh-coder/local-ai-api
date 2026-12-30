from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _non_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("Value cannot be empty or whitespace only")
    return value.strip()


class NoteFields(BaseModel):
    title: str = Field(
        min_length=1,
        max_length=200,
        examples=["A small idea worth keeping"],
        description="A concise note title, up to 200 characters.",
    )
    content: str = Field(
        min_length=1,
        max_length=20_000,
        examples=["Keep the first version simple, then improve it with real feedback."],
        description="Note text, up to 20,000 characters.",
    )

    @field_validator("title", "content")
    @classmethod
    def strip_and_validate_text(cls, value: str) -> str:
        return _non_blank(value)


class NoteCreate(NoteFields):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "title": "A small idea worth keeping",
        "content": "Keep the first version simple, then improve it with real feedback.",
    }]})


class NoteUpdate(NoteFields):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "title": "A refined idea",
        "content": "The updated note replaces both the title and the content.",
    }]})


class NoteRead(NoteFields):
    id: int
    model_config = ConfigDict(from_attributes=True)


class QuestionCreate(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=5_000,
        examples=["What makes a REST API easy to maintain?"],
        description="A question for the local Ollama model, up to 5,000 characters.",
    )

    @field_validator("question")
    @classmethod
    def strip_and_validate_question(cls, value: str) -> str:
        return _non_blank(value)


class QARead(BaseModel):
    id: int
    question: str
    answer: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AIStatus(BaseModel):
    status: str = Field(examples=["ready", "model_missing", "offline"])
    model: str = Field(examples=["llama3.2:1b"])
    available: bool
