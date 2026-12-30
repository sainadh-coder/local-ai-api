from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import ai, models, schemas
from .database import Base, engine, get_db


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Local AI-Powered CRUD API",
    summary="A private notes API with local Ollama answers and persistent history.",
    description=(
        "Create and manage notes with SQLite, ask a locally running Ollama model, "
        "and review saved question history. No hosted AI key is needed."
    ),
    version="1.0.0",
    contact={"name": "Sainadh"},
)

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/health", tags=["System"], summary="Check API health", response_description="API health status")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get(
    "/ai/status",
    response_model=schemas.AIStatus,
    tags=["AI"],
    summary="Check Ollama and the configured model",
    response_description="Live Ollama availability and configured model name",
)
def ai_status() -> dict[str, str | bool]:
    return ai.get_status()


@app.post(
    "/notes",
    response_model=schemas.NoteRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Notes"],
    summary="Create a note",
    response_description="The saved note",
)
def create_note(data: schemas.NoteCreate, db: Session = Depends(get_db)) -> models.Note:
    note = models.Note(title=data.title, content=data.content)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@app.get(
    "/notes",
    response_model=list[schemas.NoteRead],
    tags=["Notes"],
    summary="List and search notes",
    response_description="Notes ordered newest first",
)
def list_notes(
    q: str | None = Query(default=None, max_length=200, description="Optional case-insensitive title or content search."),
    db: Session = Depends(get_db),
) -> list[models.Note]:
    statement = select(models.Note).order_by(models.Note.id.desc())
    if q and q.strip():
        term = f"%{q.strip()}%"
        statement = statement.where(or_(models.Note.title.ilike(term), models.Note.content.ilike(term)))
    return list(db.scalars(statement).all())


@app.get(
    "/notes/{note_id}",
    response_model=schemas.NoteRead,
    tags=["Notes"],
    summary="Get one note",
    responses={404: {"description": "Note not found"}},
)
def get_note(note_id: int, db: Session = Depends(get_db)) -> models.Note:
    note = db.get(models.Note, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@app.put(
    "/notes/{note_id}",
    response_model=schemas.NoteRead,
    tags=["Notes"],
    summary="Replace a note",
    responses={404: {"description": "Note not found"}},
)
def update_note(note_id: int, data: schemas.NoteUpdate, db: Session = Depends(get_db)) -> models.Note:
    note = db.get(models.Note, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    note.title = data.title
    note.content = data.content
    db.commit()
    db.refresh(note)
    return note


@app.delete(
    "/notes/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Notes"],
    summary="Delete a note",
    responses={404: {"description": "Note not found"}},
)
def delete_note(note_id: int, db: Session = Depends(get_db)) -> Response:
    note = db.get(models.Note, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    db.delete(note)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post(
    "/ai/ask",
    response_model=schemas.QARead,
    status_code=status.HTTP_201_CREATED,
    tags=["AI"],
    summary="Ask the local Ollama model",
    response_description="The answer and saved history record",
    responses={503: {"description": "Ollama is unavailable, timed out, or missing the configured model"}},
)
def ask_ai(data: schemas.QuestionCreate, db: Session = Depends(get_db)) -> models.QAHistory:
    try:
        answer = ai.ask_model(data.question)
    except ai.OllamaModelMissing as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ai.OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    record = models.QAHistory(question=data.question, answer=answer)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@app.get(
    "/ai/history",
    response_model=list[schemas.QARead],
    tags=["AI"],
    summary="List saved AI questions and answers",
    response_description="Saved history, newest first",
)
def ai_history(db: Session = Depends(get_db)) -> list[models.QAHistory]:
    statement = select(models.QAHistory).order_by(models.QAHistory.created_at.desc(), models.QAHistory.id.desc())
    return list(db.scalars(statement).all())
