"""Benchmark local summary models (D13): latency and saved summaries.

Usage: uv run python -W ignore::FutureWarning scripts/summary_bench.py <model-id> [...]
Takes the first 10 petitions (by id) of each language style from data/generated/petitions.jsonl,
masks PII like the pipeline does, runs each model warm, and saves results/summary_bench_<model>_<time>.json.
"""
import json
import os
import statistics
import sys
import time
from datetime import datetime

import kural.config as cfg  # first: sets HF_HOME inside the repo
from kural.clean import mask_pii

PER_STYLE = 10


def load_petitions():
    rows = [json.loads(l) for l in open(cfg.DATA_DIR / "generated" / "petitions.jsonl")]
    picked = []
    for lang in ["en", "ta", "hi", "tanglish"]:
        picked += sorted((r for r in rows if r["language"] == lang), key=lambda r: r["id"])[:PER_STYLE]
    return picked


def bench(model_id, petitions):
    os.environ["KURAL_SUMMARY_MODEL"] = model_id
    from kural import summary
    summary._model, summary._load_failed = None, False
    t = time.perf_counter()
    ok = summary.warm_up()
    load_s = time.perf_counter() - t
    if not ok:
        raise RuntimeError("model failed to load")
    out = []
    for p in petitions:
        masked = mask_pii(p["text"])
        t = time.perf_counter()
        s = summary._llm_summary(masked, p["language"], p["department"], p["urgency"])
        out.append({"id": p["id"], "language": p["language"], "department": p["department"],
                    "text": masked, "summary": s, "latency_s": round(time.perf_counter() - t, 4)})
    lat = sorted(r["latency_s"] for r in out)
    stats = {"load_s": round(load_s, 2), "median_s": round(statistics.median(lat), 3),
             "p95_s": round(lat[int(0.95 * (len(lat) - 1) + 0.5)], 3), "n": len(lat)}
    return stats, out


if __name__ == "__main__":
    petitions = load_petitions()
    for model_id in sys.argv[1:]:
        try:
            stats, out = bench(model_id, petitions)
        except Exception as e:
            print(f"{model_id}: FAILED {type(e).__name__}: {e}")
            continue
        path = cfg.REPO_ROOT / "results" / f"summary_bench_{model_id.split('/')[-1]}_{datetime.now():%Y%m%d-%H%M%S}.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"model": model_id, "stats": stats, "summaries": out},
                                   ensure_ascii=False, indent=1))
        print(f"{model_id}: {stats}  -> {path.name}")
