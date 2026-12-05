import json
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from ..documents import Document
from .models import MODEL_NAME, MODEL_REVISION, VECTOR_DIMENSION, load_embedding_model

BATCH_SIZE = 16


def passage_text(chunk):
    title = chunk.metadata.get("title", "")
    if title and chunk.metadata["source"] != "tldr":
        return f"passage: {title}\n{chunk.page_content}"
    return f"passage: {chunk.page_content}"


def encode_rows(chunks):
    rows = []
    fingerprint = sha256()
    for chunk in chunks:
        metadata = json.dumps(chunk.metadata, ensure_ascii=False, sort_keys=True)
        row = (chunk.metadata["chunk_id"], chunk.page_content, metadata)
        rows.append(row)
        fingerprint.update(json.dumps(row, ensure_ascii=False).encode("utf-8") + b"\n")

    if not rows:
        raise ValueError("chunks خالی است.")
    if len({row[0] for row in rows}) != len(rows):
        raise ValueError("chunk_id تکراری در chunks پیدا شد.")

    manifest = {
        "model": MODEL_NAME,
        "revision": MODEL_REVISION,
        "dimensions": VECTOR_DIMENSION,
        "chunks": len(rows),
        "sha256": fingerprint.hexdigest(),
    }
    return rows, manifest


def open_index(path):
    return sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)


def read_manifest(db):
    return json.loads(db.execute("SELECT value FROM index_manifest WHERE id = 1").fetchone()[0])


def index_matches(path, manifest):
    if not path.is_file():
        return False
    try:
        with closing(open_index(path)) as db:
            return (
                read_manifest(db) == manifest
                and db.execute("SELECT COUNT(*) FROM vector_chunks").fetchone()[0] == manifest["chunks"]
            )
    except (sqlite3.Error, TypeError, ValueError):
        return False


def build_vector_index(chunks: list[Document], path: Path, model_dir: Path):
    path = Path(path)
    rows, manifest = encode_rows(chunks)
    if index_matches(path, manifest):
        print(f"نمایهٔ موجود: {path}")
        return manifest

    model = load_embedding_model(model_dir)
    vectors = model.encode(
        [passage_text(chunk) for chunk in chunks],
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=True,
    )
    vectors = np.asarray(vectors, dtype="<f4")
    if vectors.shape != (len(rows), VECTOR_DIMENSION) or not np.isfinite(vectors).all():
        raise ValueError(f"بردارهای مدل معتبر نیستند: {vectors.shape}")

    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as staging_dir:
        staging = Path(staging_dir) / path.name
        with closing(sqlite3.connect(staging)) as db, db:
            db.execute("CREATE TABLE index_manifest (id INTEGER PRIMARY KEY, value TEXT NOT NULL)")
            db.execute("""
                CREATE TABLE vector_chunks (
                    id TEXT NOT NULL UNIQUE,
                    page_content TEXT NOT NULL,
                    metadata TEXT NOT NULL,
                    embedding BLOB NOT NULL
                )
            """)
            db.execute("INSERT INTO index_manifest VALUES (1, ?)", (json.dumps(manifest),))
            db.executemany(
                "INSERT INTO vector_chunks VALUES (?, ?, ?, ?)",
                ((*row, vector.tobytes()) for row, vector in zip(rows, vectors, strict=True)),
            )
        staging.replace(path)

    return manifest


def load_vector_index(path):
    with closing(open_index(path)) as db:
        manifest = read_manifest(db)
        rows = db.execute("""
            SELECT page_content, metadata, embedding
            FROM vector_chunks ORDER BY rowid
        """).fetchall()

    if not rows or len(rows) != manifest["chunks"]:
        raise ValueError("تعداد رکوردهای نمایه با مشخصات ثبت‌شده هم‌خوانی ندارد.")
    docs = [Document(text, json.loads(meta)) for text, meta, _ in rows]
    vectors = np.stack([np.frombuffer(blob, dtype="<f4") for _, _, blob in rows])
    if vectors.shape != (manifest["chunks"], manifest["dimensions"]):
        raise ValueError("ابعاد بردارهای ذخیره‌شده معتبر نیست.")
    return docs, vectors, manifest
