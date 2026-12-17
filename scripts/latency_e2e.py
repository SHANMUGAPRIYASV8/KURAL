"""End-to-end latency of Kural.process() (SPEC promise 15: < 1 s per petition including summary).

Usage: uv run python -W ignore::FutureWarning scripts/latency_e2e.py
       KURAL_SUMMARY_MODEL=off uv run python -W ignore::FutureWarning scripts/latency_e2e.py

Runs 40 petitions (the first 10 by id of each style: en, ta, hi, tanglish), one at a time, after the
pipeline and summary model are warm. latency_ms is what process() reports (mask, detect language,
embed, classify, urgency rules, summary, duplicate search, queue write). The summary share is measured
by timing summarise() separately inside the same run. Saves results/latency_e2e_<time>.json.
The queue and override files go to a temporary folder, so data/queue.jsonl is untouched.
"""
import json
import os
import platform
import statistics
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path

import kural.config as cfg  # first: sets HF_HOME inside the repo
from kural import summary
from kural.pipeline import Kural

PER_STYLE = 10


def pct(values, q):
    values = sorted(values)
    return values[int(q * (len(values) - 1) + 0.5)]


def machine():
    def sh(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()
        except Exception:
            return None
    ram = sh(["sysctl", "-n", "hw.memsize"])
    return {"machine": platform.machine(), "platform": platform.platform(),
            "cpu": sh(["sysctl", "-n", "machdep.cpu.brand_string"]),
            "ram_gb": round(int(ram) / 2**30) if ram else None}


def main():
    rows = [json.loads(l) for l in open(cfg.DATA_DIR / "generated" / "petitions.jsonl", encoding="utf-8")]
    picked = []
    for lang in ["en", "ta", "hi", "tanglish"]:
        picked += sorted((r for r in rows if r["language"] == lang), key=lambda r: r["id"])[:PER_STYLE]

    tmp = Path(tempfile.mkdtemp())
    kural = Kural(queue_file=tmp / "queue.jsonl", overrides_file=tmp / "overrides.jsonl")
    kural.process("Warm up petition: street light not working near the bus stand", ward="W01", id="warmup")

    # Time summarise() alone by wrapping it, so the share is measured in the same run.
    import kural.pipeline as pipeline
    real, spent = pipeline.summarise, []

    def timed(*args, **kw):
        t = time.perf_counter()
        out = real(*args, **kw)
        spent.append((time.perf_counter() - t) * 1000)
        return out
    pipeline.summarise = timed

    totals, methods = [], {}
    for r in picked:
        res = kural.process(r["text"], ward=r["ward"], id="lat-" + r["id"])
        totals.append(res["latency_ms"])
        methods[res["summary_method"]] = methods.get(res["summary_method"], 0) + 1
    pipeline.summarise = real

    stats = {
        "n": len(totals), "summary_method_counts": methods,
        "total_ms_median": round(statistics.median(totals), 1), "total_ms_p95": round(pct(totals, 0.95), 1),
        "total_ms_max": round(max(totals), 1),
        "summary_ms_median": round(statistics.median(spent), 1), "summary_ms_p95": round(pct(spent, 0.95), 1),
        "summary_share_of_median": round(statistics.median(spent) / statistics.median(totals), 3),
    }
    print(json.dumps(stats, indent=1))
    mode = "off" if os.environ.get("KURAL_SUMMARY_MODEL", "").lower() == "off" else "on"
    out = cfg.REPO_ROOT / "results" / f"latency_e2e_summary-{mode}_{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps({"summary": mode, "machine": machine(), "stats": stats,
                               "per_petition_ms": dict(zip([r["id"] for r in picked], totals))},
                              indent=1))
    print("saved", out.name)


if __name__ == "__main__":
    main()
