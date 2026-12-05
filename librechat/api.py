import os
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

from .config import DEFAULT_DATA_DIR
from .generation.answer import answer_question
from .generation.groq_client import create_client


app = FastAPI(title= "Librechat API")
DATA_DIR= Path(__file__).resolve().parents[1] / "data"
WEB_DIR = Path(__file__).with_name("web")
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


class Chat_Request(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True , min_length=1)]


@app.post("/api/chat")
def chat(body:Chat_Request):
    if not (DATA_DIR / "vector_index.sqlite").is_file():
        raise HTTPException(503, "فایل نمایه در پوشهٔ data پیدا نشد.")

    if not os.getenv("GROQ_API_KEY", "").strip():
        raise HTTPException(503, "متغیر GROQ_API_KEY تنظیم نشده است.")

    with create_client() as client:
        command, answer, references = answer_question(body.question, client, data_dir= DATA_DIR)

    sources = []
    for number, hit in references:
        meta= hit["metadata"]
        sources.append({
            "id": number,
            "title": meta.get("title") or meta["source"],
            "url": meta.get("url"),
            "page": meta.get("page"),
        }) 

    return {
        "answer": answer,
        "command": command or None,
        "sources": sources
    }

@app.get("/", include_in_schema=False)
def chat_page():
    return FileResponse(WEB_DIR / "index.html")