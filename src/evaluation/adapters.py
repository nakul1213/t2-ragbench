from pathlib import Path
import json


def get_path(obj, path):
    cur = obj
    for part in path.split("."):
        if isinstance(cur, dict): cur = cur.get(part)
        elif isinstance(cur, list) and part.isdigit(): cur = cur[int(part)] if int(part) < len(cur) else None
        else: return None
    return cur


def first_value(obj, paths):
    for path in paths:
        value = get_path(obj, path)
        if value is not None and value != "": return value
    return None


def load_jsonl(path):
    with Path(path).open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            if line.strip():
                try: yield json.loads(line)
                except json.JSONDecodeError as e: raise ValueError(f"Invalid JSON at {path}:{line_no}: {e}")


def normalize_example(row, question_path=None, answer_path=None, ids_path=None, texts_path=None):
    qpaths = [question_path] if question_path else ["question", "qa.question", "query"]
    apaths = [answer_path] if answer_path else ["answer", "qa.answer", "gold_answer", "target"]
    ipaths = [ids_path] if ids_path else ["gold_evidence_ids", "gold_inds", "qa.gold_inds", "evidence_ids"]
    tpaths = [texts_path] if texts_path else ["gold_evidence", "evidence_texts", "supporting_facts"]
    question = first_value(row, qpaths)
    if question is None: raise ValueError("Could not find question field; pass --question-path")
    answer = first_value(row, apaths)
    ids = first_value(row, ipaths) or []
    texts = first_value(row, tpaths) or []
    if isinstance(ids, str): ids = [ids]
    if isinstance(texts, str): texts = [texts]
    return {"question": str(question), "answer": None if answer is None else str(answer),
            "gold_ids": list(ids) if isinstance(ids, (list, tuple, set)) else [ids],
            "gold_texts": list(texts) if isinstance(texts, (list, tuple, set)) else [texts], "raw": row}
