import argparse, json
from rag_retriever.config import Settings
from rag_retriever.pipeline import build_retriever
from .runner import run_retrieval_eval, run_answer_eval


def main():
    p = argparse.ArgumentParser("RAG evaluation")
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("retrieval", help="Evaluate retriever against labeled JSONL")
    r.add_argument("--input", required=True); r.add_argument("--output", default="artifacts/evaluation")
    r.add_argument("--top-k", type=int, default=10); r.add_argument("--question-path")
    r.add_argument("--answer-path"); r.add_argument("--ids-path"); r.add_argument("--texts-path")
    r.add_argument("--rebuild-index", action="store_true")
    a = sub.add_parser("answers", help="Evaluate generated answers in JSONL")
    a.add_argument("--input", required=True); a.add_argument("--output", default="artifacts/evaluation")
    args = p.parse_args()
    if args.command == "retrieval":
        settings = Settings()
        retriever = build_retriever(settings, rebuild=args.rebuild_index)
        result = run_retrieval_eval(retriever, args.input, args.output, args.top_k,
                                    args.question_path, args.answer_path, args.ids_path, args.texts_path)
    else: result = run_answer_eval(args.input, args.output)
    print(json.dumps(result, indent=2))

if __name__ == "__main__": main()
