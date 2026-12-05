import re
import json
from hashlib import sha256

from ..documents import Document

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
PROSE_BOUNDARIES = tuple(re.compile(pattern) for pattern in (r"\n{2,}", r"[.!?؟…](?=\s)", r"\s+"))
EXAMPLE_START = re.compile(r"(?m)^- [^\n]+\n(?:[ \t]*\n)*[ \t]*`")


def split_prose(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    if not 0 <= overlap < size:
        raise ValueError("overlap باید نامنفی و کوچک‌تر از size باشد.")

    start = 0
    parts = []
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            search_from = start + max(int(size * 0.65), overlap)
            for boundary in PROSE_BOUNDARIES:
                ends = [match.end() for match in boundary.finditer(text, search_from, end)]
                if ends:
                    end = ends[-1]
                    break

        part = text[start:end].strip()
        if part:
            parts.append(part)
        if end == len(text):
            break

        start = end - overlap
        while 0 < start < end and not (text[start - 1].isspace() or text[start].isspace()):
            start += 1

    return parts


def split_tldr(markdown, size=CHUNK_SIZE):
    if len(markdown) <= size:
        return [markdown] if markdown.strip() else []

    starts = [match.start() for match in EXAMPLE_START.finditer(markdown)]
    if not starts:
        return [markdown]

    header = markdown[:starts[0]].strip()
    parts = []
    current = header

    for start, end in zip(starts, starts[1:] + [len(markdown)]):
        example = markdown[start:end].strip()
        combined = "\n\n".join(filter(None, (current, example)))
        if current != header and len(combined) > size:
            parts.append(current)
            current = "\n\n".join(filter(None, (header, example)))
        else:
            current = combined

    parts.append(current)
    return parts


def make_chunks(docs):
    result = []
    for doc in docs:
        meta = doc.metadata
        source_key = (
            meta["source"],
            meta.get("path") or meta.get("url") or meta["title"],
            meta.get("page"),
        )
        doc_id = sha256(json.dumps(source_key, ensure_ascii=False).encode("utf-8")).hexdigest()[:20]
        if meta["source"] == "tldr":
            parts = split_tldr(doc.page_content)
        else:
            parts = split_prose(doc.page_content)

        for index, text in enumerate(parts, start=1):
            result.append(Document(text, {
                **meta,
                "document_id": doc_id,
                "chunk_id": f"{doc_id}-{index}",
                "chunk_index": index,
                "chunk_count": len(parts),
            }))
    return result
