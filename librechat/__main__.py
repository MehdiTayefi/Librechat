import argparse
import sqlite3
from pathlib import Path

from .pipeline import DEFAULT_DATA_DIR, chunk_stage, index_stage, load_stage, open_search, prepare_stage
from .search.retrieval import show_results


def main() -> None:
    parser = argparse.ArgumentParser(prog="librechat", description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    stages = parser.add_subparsers(dest="stage", required=True)

    stages.add_parser("load", help="Load the source documents")
    stages.add_parser("prepare", help="Clean the documents")
    stages.add_parser("chunk", help="Split the clean documents")
    stages.add_parser("index", help="Build or reuse the SQLite index")
    search_parser = stages.add_parser("retrieve", help="Search the existing SQLite index")
    search_parser.add_argument("query")
    search_parser.add_argument("--top-k", type=int, default=5)
    search_parser.add_argument("--source")
    args = parser.parse_args()

    try:
        if args.stage == "load":
            docs = load_stage(args.data_dir)
            print(f"{len(docs):,} سند در {args.data_dir / 'documents.jsonl'}")
        elif args.stage == "prepare":
            docs, duplicates = prepare_stage(args.data_dir)
            print(f"{len(docs):,} سند پاک‌شده در {args.data_dir / 'clean_documents.jsonl'}")
            print(f"{len(duplicates):,} فایل HTML تکراری")
        elif args.stage == "chunk":
            chunks = chunk_stage(args.data_dir)
            print(f"{len(chunks):,} قطعه در {args.data_dir / 'chunks.jsonl'}")
        elif args.stage == "index":
            index = index_stage(args.data_dir)
            print(f"{index['chunks']:,} بردار {index['dimensions']}بعدی در {args.data_dir / 'vector_index.sqlite'}")
        else:
            search = open_search(args.data_dir)
            results = search(args.query, source=args.source, top_k=args.top_k)
            show_results(args.query, results)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"librechat: {exc}\n")


if __name__ == "__main__":
    main()
