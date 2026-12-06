import argparse
import json
from .config import Settings
from .pipeline import build_retriever


def main() -> None:
    parser = argparse.ArgumentParser(description="Hybrid financial RAG retriever")
    subparsers = parser.add_subparsers(dest="command", required=True)
    build_parser = subparsers.add_parser("build", help="Build or rebuild retrieval indexes")
    build_parser.add_argument("--rebuild", action="store_true")
    query_parser = subparsers.add_parser("query", help="Retrieve relevant chunks")
    query_parser.add_argument("query")
    query_parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()
    settings = Settings()
    if args.command == "build":
        build_retriever(settings, rebuild=args.rebuild)
        print(f"Index ready: {settings.index_dir}")
    else:
        retriever = build_retriever(settings)
        print(json.dumps([item.to_dict() for item in retriever.retrieve(args.query, top_k=args.top_k)], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
