import math
import re
from collections import Counter


def _norm(s):
    s = str(s).lower().replace(",", "")
    s = re.sub(r"[$₹€£]", "", s)
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9.% -]", " ", s)).strip()


def _tokens(s):
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", str(s).lower())


def relevant(chunk, gold_ids=(), gold_texts=()):
    ids = {str(x) for x in gold_ids if x is not None}
    c = chunk.chunk if hasattr(chunk, "chunk") else chunk
    candidates = {str(getattr(c, "chunk_id", "")), str(getattr(c, "document_id", "")), str(getattr(c, "source_id", ""))}
    if ids.intersection(candidates):
        return True
    text = _norm(getattr(c, "text", ""))
    return any(_norm(g) and (_norm(g) in text or text in _norm(g)) for g in gold_texts)


def retrieval_metrics(retrieved, gold_ids=(), gold_texts=(), ks=(1, 3, 5, 10)):
    flags = [relevant(x, gold_ids, gold_texts) for x in retrieved]
    total_gold = max(1, len(set(map(str, gold_ids)))) if gold_ids else 1
    out = {}
    for k in ks:
        top = flags[:k]
        hits = sum(top)
        out[f"hit_rate@{k}"] = float(hits > 0)
        out[f"precision@{k}"] = hits / k
        out[f"recall@{k}"] = min(1.0, hits / total_gold)
        out[f"mrr@{k}"] = next((1.0 / i for i, v in enumerate(top, 1) if v), 0.0)
        dcg = sum(1.0 / math.log2(i + 1) for i, v in enumerate(top, 1) if v)
        ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(total_gold, k) + 1))
        out[f"ndcg@{k}"] = dcg / ideal if ideal else 0.0
    return out


def answer_metrics(prediction, reference):
    p, r = _norm(prediction), _norm(reference)
    exact = float(p == r)
    pt, rt = _tokens(prediction), _tokens(reference)
    common = sum((Counter(pt) & Counter(rt)).values())
    precision = common / len(pt) if pt else 0.0
    recall = common / len(rt) if rt else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    # Numeric exact match is useful for financial QA; punctuation/currency symbols are ignored.
    nums = lambda s: re.findall(r"-?\d+(?:,\d{3})*(?:\.\d+)?%?", str(s).replace(",", ""))
    pn, rn = nums(prediction), nums(reference)
    numeric_em = float(bool(rn) and pn == rn)
    return {"answer_exact_match": exact, "answer_token_f1": f1, "answer_numeric_exact_match": numeric_em}
