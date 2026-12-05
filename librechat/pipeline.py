from functools import partial
from pathlib import Path

from .config import DEFAULT_DATA_DIR
from .corpus.chunking import make_chunks
from .documents import Document, read_documents, write_documents
from .search.hybrid import make_hybrid_search
from .search.indexing import build_vector_index, load_vector_index
from .corpus.loading import load_documents
from .search.models import MODEL_NAME, MODEL_REVISION, VECTOR_DIMENSION, load_embedding_model
from .corpus.preprocessing import prepare_documents
from .search.retrieval import retrieve


MODEL_CACHE = Path("models/multilingual-e5-small") / MODEL_REVISION


def load_stage(data_dir: Path = DEFAULT_DATA_DIR) -> list[Document]:
    docs = load_documents(data_dir)
    write_documents(data_dir / "documents.jsonl", docs)
    return docs


def prepare_stage(data_dir: Path = DEFAULT_DATA_DIR) -> tuple[list[Document], list[dict]]:
    docs = read_documents(data_dir / "documents.jsonl")
    clean_docs, duplicates = prepare_documents(docs)
    write_documents(data_dir / "clean_documents.jsonl", clean_docs)
    return clean_docs, duplicates


def chunk_stage(data_dir: Path = DEFAULT_DATA_DIR) -> list[Document]:
    docs = read_documents(data_dir / "clean_documents.jsonl")
    chunks = make_chunks(docs)
    write_documents(data_dir / "chunks.jsonl", chunks)
    return chunks


def index_stage(data_dir: Path = DEFAULT_DATA_DIR) -> dict:
    chunks = read_documents(data_dir / "chunks.jsonl")
    model_dir = data_dir / MODEL_CACHE
    return build_vector_index(chunks, data_dir / "vector_index.sqlite", model_dir)


def open_search(data_dir: Path = DEFAULT_DATA_DIR, *, hybrid=False):
    path = data_dir / "vector_index.sqlite"
    if not path.is_file():
        raise FileNotFoundError(f"نمایهٔ مرحلهٔ چهارم پیدا نشد: {path}")

    indexed_chunks, index_vectors, info = load_vector_index(path)
    if (info["model"], info["revision"], info["dimensions"]) != (
        MODEL_NAME, MODEL_REVISION, VECTOR_DIMENSION
    ):
        raise ValueError("مدل یا نسخهٔ نمایه با تنظیمات بازیابی هم‌خوانی ندارد.")

    model_dir = data_dir / MODEL_CACHE
    model = load_embedding_model(model_dir)
    if hybrid:
        return make_hybrid_search(indexed_chunks, index_vectors, model)
    return partial(retrieve, indexed_chunks=indexed_chunks, index_vectors=index_vectors, retrieval_model=model)
