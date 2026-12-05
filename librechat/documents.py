import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory


@dataclass
class Document:
    page_content: str
    metadata: dict


def read_documents(path: str | Path) -> list[Document]:
    path = Path(path)
    with path.open(encoding="utf-8") as stream:
        return [Document(**json.loads(line)) for line in stream if line.strip()]


def write_documents(path: str | Path, documents: Iterable[Document]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temporary:
        staging = Path(temporary) / path.name
        with staging.open("w", encoding="utf-8", newline="\n") as stream:
            for doc in documents:
                row = {"page_content": doc.page_content, "metadata": doc.metadata}
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        staging.replace(path)
