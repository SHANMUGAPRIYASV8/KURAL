"""Measure OCR quality and what it does to triage. No humans needed for the rendered images.

    uv run python scripts/ocr_bench.py                       # the rendered images (easy best case)
    uv run python scripts/ocr_bench.py --images data/ocr_samples/scans --texts data/test_sheet_prefilled.csv
        # the team's real scans / phone photos, named by test id (EN-04.jpg, TA-02.png, ...)

--texts is a CSV (columns id,text, like the test sheet) or a JSONL file (fields id,text) holding the
ORIGINAL text of each petition. An image named <id>.png / .jpg is matched to the row with that id.
For each image: OCR it, compute the character error rate (CER) against the original, run the
pipeline on both texts, and compare the department and the urgency.
Style = the row's "language" column (en, ta, hi, ta_mixed, tanglish). Saves results/ocr_bench_<time>.json.
Rendered images are perfect digital text: real scans and photos will score worse.
"""
import argparse
import csv
import json
import os
import statistics
import tempfile
from datetime import datetime
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SUPPORTED = {"en", "ta", "ta_mixed", "tanglish"}  # hi is NOT supported by the Tamil + English reader


def normalise(text: str) -> str:
    """Collapse every run of whitespace (spaces, tabs, newlines) to one space."""
    return " ".join(text.split())


def edit_distance(a: str, b: str) -> int:
    """Plain Levenshtein distance: the fewest single-character inserts, deletes or replacements
    that turn a into b. Classic dynamic programme, keeping only one previous row."""
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            current.append(min(previous[j] + 1,                # delete ca
                               current[j - 1] + 1,             # insert cb
                               previous[j - 1] + (ca != cb)))  # replace (free if equal)
        previous = current
    return previous[-1]


def cer(original: str, ocr: str) -> float:
    """Character error rate = edit distance / length of the original, after whitespace normalisation."""
    original, ocr = normalise(original), normalise(ocr)
    return edit_distance(original, ocr) / max(len(original), 1)


def load_texts(path: Path) -> dict:
    """id -> {"text", "language"} from a CSV or JSONL file. Rows with empty text are skipped."""
    if path.suffix == ".jsonl":
        rows = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    else:
        rows = list(csv.DictReader(open(path, encoding="utf-8", newline="")))
    return {r["id"]: {"text": r["text"], "language": r.get("language", "?")} for r in rows if r.get("text", "").strip()}


def main() -> None:
    # The benchmark compares labels only, so skip the slow summary model. Set here, not at import
    # time, so importing this file (e.g. from tests) never switches the summary off for others.
    os.environ.setdefault("KURAL_SUMMARY_MODEL", "off")
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", default=str(REPO / "data/ocr_samples/rendered"))
    ap.add_argument("--texts", default=str(REPO / "data/generated/petitions.jsonl"))
    args = ap.parse_args()

    # torch (via the OCR reader) must be loaded BEFORE the pipeline: the other order crashed this Mac
    # (segmentation fault, probably two copies of the OpenMP library fighting). Order fixes it.
    from kural.ocr import get_reader, image_to_text
    get_reader()
    from kural.pipeline import Kural

    originals = load_texts(Path(args.texts))
    files = sorted(p for p in Path(args.images).iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"})
    tmp = Path(tempfile.mkdtemp())  # throw-away queue files, so the benchmark never touches the real queue
    kural = Kural(queue_file=tmp / "q.jsonl", overrides_file=tmp / "o.jsonl")

    results = []
    for f in files:
        if f.stem not in originals:
            print("skipped (no original text for this id):", f.name)
            continue
        original = originals[f.stem]
        text, confidence, seconds = image_to_text(f.read_bytes())
        a = kural.process(original["text"], id=f"orig-{f.stem}")
        b = kural.process(text or " ", id=f"ocr-{f.stem}")
        results.append({"id": f.stem, "style": original["language"], "cer": round(cer(original["text"], text), 4),
                        "ocr_confidence": round(confidence, 3), "ocr_seconds": round(seconds, 2),
                        "same_department": a["department"] == b["department"],
                        "same_urgency": a["urgency"] == b["urgency"], "ocr_text": text})
        print(f"{f.stem}: CER {results[-1]['cer']:.3f}, dept same {results[-1]['same_department']}, "
              f"urgency same {results[-1]['same_urgency']}, {seconds:.1f}s")

    summary = {}
    print(f"\n{'style':10} {'n':>3} {'median CER':>11} {'dept agree':>11} {'urg agree':>10} {'median s':>9}")
    for style in sorted({r["style"] for r in results}):
        rows = [r for r in results if r["style"] == style]
        s = {"n": len(rows), "median_cer": round(statistics.median(r["cer"] for r in rows), 4),
             "dept_agreement": round(sum(r["same_department"] for r in rows) / len(rows), 3),
             "urgency_agreement": round(sum(r["same_urgency"] for r in rows) / len(rows), 3),
             "median_ocr_seconds": round(statistics.median(r["ocr_seconds"] for r in rows), 2),
             "claimed": style in SUPPORTED}
        summary[style] = s
        note = "" if s["claimed"] else "  (not supported: Tamil+English reader)"
        print(f"{style:10} {s['n']:>3} {s['median_cer']:>11.3f} {s['dept_agreement']:>11.2f} "
              f"{s['urgency_agreement']:>10.2f} {s['median_ocr_seconds']:>9.2f}{note}")

    out = REPO / "results" / f"ocr_bench_{datetime.now():%Y%m%d-%H%M%S}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"images": args.images, "texts": args.texts, "per_style": summary,
                               "per_image": results}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("saved", out)


if __name__ == "__main__":
    main()
