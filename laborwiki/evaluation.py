"""Exploratory evaluation. Never fabricates scores when a model is unavailable."""
import csv
import datetime
import hashlib
import json
from collections import Counter
from pathlib import Path

from .engine import ROOT, KnowledgeBase
from .model import LocalModel
from .pipeline import analyze


def evaluate(limit=3, variants=("A", "B", "C"), model_name="qwen3:4b", backend="ollama", output_dir=None):
    cases_path = ROOT / "data/evaluation_cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))[:limit]
    model = LocalModel(backend, model_name)
    if not model.status()["ready"]:
        raise RuntimeError("請先啟動本機模型並下載指定模型；未產生任何假評估分數。")
    rows = []
    kb = KnowledgeBase()
    for case in cases:
        for variant in variants:
            print(f"{case['id']} / {variant}", flush=True)
            try:
                result = analyze("請只判斷以下唯一核心主張；若必要事實缺少就判資訊不足。\n" + case["input"], variant, model=model, kb=kb)
                predicted = result["claims"][0]["verdict"]
                rows.append({"case_id": case["id"], "topic": case["topic"], "variant": variant, "expected": case["expected"], "predicted": predicted, "correct": predicted == case["expected"], "error": None, "model_disagreement": any(c.get("uncertainty_reason")=="model_disagreement" for c in result["claims"]), "result": result})
            except Exception as exc:
                rows.append({"case_id": case["id"], "topic": case["topic"], "variant": variant, "expected": case["expected"], "predicted": None, "correct": False, "error": str(exc), "model_disagreement": False, "result": None})
    summary = []
    for v in variants:
        group = [r for r in rows if r["variant"] == v]
        complete = [r for r in group if not r["error"]]
        summary.append({"variant": v, "total": len(group), "completed": len(complete), "errors": len(group) - len(complete), "model_disagreements": sum(r.get("model_disagreement",False) for r in group), "correct": sum(r["correct"] for r in complete), "accuracy_completed": sum(r["correct"] for r in complete) / len(complete) if complete else None, "success_over_all": sum(r["correct"] for r in complete) / len(group) if group else None})
    wiki_bytes = b"".join(p.name.encode() + p.read_bytes() for p in sorted((ROOT / "wiki").glob("*.md")))
    report = {"status": "exploratory", "created": datetime.datetime.now(datetime.timezone.utc).isoformat(), "model": model_name, "backend": backend, "temperature": 0, "seed": 42, "dataset_sha256": hashlib.sha256(cases_path.read_bytes()).hexdigest(), "sources_sha256": hashlib.sha256((ROOT / "data/sources.json").read_bytes()).hexdigest(), "wiki_sha256": hashlib.sha256(wiki_bytes).hexdigest(), "pipeline_sha256": hashlib.sha256((ROOT / "laborwiki/pipeline.py").read_bytes()).hexdigest(), "model_adapter_sha256": hashlib.sha256((ROOT / "laborwiki/model.py").read_bytes()).hexdigest(), "retry_policy": "Each answer/review stage retries invalid or inconsistent output at most once; retries included in elapsed time and usage.", "annotation_status": "來源核對草稿，未經法律專家審閱；目前為開發集，不是保留測試集", "summary": summary, "rows": rows, "notes": "同一模型同一批輸入。C整體多階段流程，不單獨歸因每一子模組。錯誤不當作成功作答，也不從總數隱藏。"}
    output = Path(output_dir or ROOT / "outputs")
    output.mkdir(exist_ok=True, parents=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = output / f"evaluation-{stamp}.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    with (output / f"evaluation-{stamp}.csv").open("w", encoding="utf-8-sig", newline="") as f:
        columns = ["case_id", "topic", "variant", "expected", "predicted", "correct", "error", "model_disagreement"]
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(path)
    return report
