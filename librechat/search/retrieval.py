import numpy as np

from ..documents import Document


def retrieve(
    query: str,
    *,
    indexed_chunks: list[Document],
    index_vectors: np.ndarray,
    retrieval_model,
    top_k: int = 5,
    source: str | None = None,
) -> list[dict]:
    query = query.strip()
    if not query:
        raise ValueError("پرسش خالی است.")
    if not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k باید یک عدد صحیح مثبت باشد.")

    rows = np.array([
        row for row, chunk in enumerate(indexed_chunks)
        if source is None or chunk.metadata["source"] == source
    ], dtype=np.intp)
    if rows.size == 0:
        return []

    query_vector = retrieval_model.encode(
        [f"query: {query}"],
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )[0]
    scores = (index_vectors @ query_vector)[rows]
    best_matches = np.argsort(-scores, kind="stable")[:top_k]

    return [
        {
            "score": float(scores[position]),
            "text": indexed_chunks[rows[position]].page_content,
            "metadata": indexed_chunks[rows[position]].metadata.copy(),
        }
        for position in best_matches
    ]


def show_results(query: str, results: list[dict]) -> None:
    print(query)
    if not results:
        print("قطعه‌ای در این منبع پیدا نشد.")

    for rank, result in enumerate(results, start=1):
        meta = result["metadata"]
        reference = meta.get("url") or meta.get("path") or meta["source"]
        if meta.get("page") is not None:
            reference += f" · صفحهٔ {meta['page']}"
        title = meta.get("title") or meta["source"]
        preview = result["text"][:400].rstrip()
        if len(result["text"]) > 400:
            preview += "…"

        print(f"\n{rank}. {title} · امتیاز {result['score']:.3f}")
        print(reference)
        print(preview)
