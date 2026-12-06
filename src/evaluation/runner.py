import json
from pathlib import Path
from statistics import mean
from .adapters import load_jsonl, normalize_example
from .metrics import retrieval_metrics, answer_metrics


def run_retrieval_eval(retriever, input_path, output_dir, top_k=10, question_path=None, answer_path=None, ids_path=None, texts_path=None):
    output = Path(output_dir); output.mkdir(parents=True, exist_ok=True)
    rows = []
    for idx, raw in enumerate(load_jsonl(input_path)):
        ex = normalize_example(raw, question_path, answer_path, ids_path, texts_path)
        found = retriever.retrieve(ex["question"], top_k=top_k)
        retrieved = [x.chunk for x in found]
        metrics = retrieval_metrics(retrieved, ex["gold_ids"], ex["gold_texts"], ks=(1, 3, 5, 10))
        rows.append({"example_id": idx, "question": ex["question"], "reference_answer": ex["answer"],
                     "retrieved": [x.to_dict() for x in found], "metrics": metrics})
    keys = sorted({k for row in rows for k in row["metrics"]})
    summary = {k: mean(row["metrics"].get(k, 0.0) for row in rows) for k in keys} if rows else {}
    summary.update({"num_examples": len(rows), "top_k": top_k})
    with (output / "retrieval_predictions.jsonl").open("w", encoding="utf-8") as f:
        for row in rows: f.write(json.dumps(row, ensure_ascii=False) + "\n")
    (output / "retrieval_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def run_answer_eval(predictions_path, output_dir):
    """Evaluate JSONL rows containing prediction and reference (or answer)."""
    output = Path(output_dir); output.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, row in enumerate(load_jsonl(predictions_path)):
        pred = row.get("prediction", row.get("generated_answer"))
        ref = row.get("reference", row.get("answer", row.get("gold_answer")))
        if pred is None or ref is None: raise ValueError(f"Row {i}: requires prediction and reference/answer")
        rows.append({"example_id": i, **answer_metrics(pred, ref)})
    keys = ["answer_exact_match", "answer_token_f1", "answer_numeric_exact_match"]
    summary = {k: mean(x[k] for x in rows) for k in keys} if rows else {}
    summary["num_examples"] = len(rows)
    (output / "answer_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
