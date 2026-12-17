"""End-to-end pipeline: petition text in, SPEC output-contract dict out.

    k = Kural()
    result = k.process("No water for 3 days in Gandhi Nagar", ward="W12")

Kural also owns the clerk queue (data/queue.jsonl) and the override log (data/overrides.jsonl),
so the API and the dashboard share one implementation. Only MASKED text is ever written to
disk (SPEC promise 6): process() masks first, and everything after works on the masked text.
"""
import hashlib
import json
import threading
import time
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np

from kural.clean import detect_language, mask_pii
from kural.config import CACHE_DIR, DATA_DIR, DEPARTMENTS, E5_MODEL, REPO_ROOT, URGENCY
from kural.duplicates import DUP_MODES, DuplicateFinder
from kural.models import HybridE5
from kural.multi_issue import fragment_predictions, two_problem_departments
from kural.schema import Petition, load_jsonl
from kural import summary as summary_module
from kural.summary import summarise

# needs_human thresholds (SPEC promise 5).
# ASSUMPTION: 0.5 and 0.3 are first guesses, used ONLY when no results/needs_human_*.json exists.
# The tuned pair comes from scripts/tune_needs_human.py (see needs_human_thresholds below).
CONF_THRESHOLD = 0.5  # below this top-department probability, a clerk should check
TOP2_THRESHOLD = 0.3  # second department at or above this probability: likely two problems
# ASSUMPTION: 0.6 is a first guess for the per-fragment probability (multi_issue.py), used ONLY
# when no results/needs_human_*.json holds a tuned "p_sent".
P_SENT = 0.6

# Duplicate search mode and threshold used only when no results/e5_val_*.json has them.
# ASSUMPTION: same ward + language centering (D20) with a centered-cosine threshold of 0.30,
# read off our check (true cross pairs median 0.43, same-ward non-duplicates p95 0.19);
# the tuned values come from eval (dup_mode, dup_threshold).
DEFAULT_DUP_MODE = "same_ward_centered"
DEFAULT_DUP_THRESHOLD = 0.30

TRAIN_FILE = DATA_DIR / "generated" / "petitions.jsonl"
MODEL_CACHE = CACHE_DIR / "kural_model.joblib"
QUEUE_FILE = DATA_DIR / "queue.jsonl"
OVERRIDES_FILE = DATA_DIR / "overrides.jsonl"
RESULTS_DIR = REPO_ROOT / "results"

URGENCY_RANK = {name: i for i, name in enumerate(URGENCY)}  # Critical=0 sorts first


def _now() -> str:
    return datetime.now().isoformat(timespec="microseconds")


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _append_jsonl(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _rewrite_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def dup_config_from_results() -> tuple[str, float]:
    """(dup_mode, dup_threshold) from the newest results/e5_val_*.json that has both, else the
    ASSUMPTION defaults above. The two belong together: a threshold is only meaningful for the
    mode it was tuned for."""
    # A results/dup_config_*.json (a threshold re-chosen on a development set, D27) wins over
    # the threshold tuned on generated validation data.
    paths = sorted(RESULTS_DIR.glob("dup_config_*.json"), reverse=True)
    paths += sorted(RESULTS_DIR.glob("e5_val_*.json"), reverse=True)
    for path in paths:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        mode, value = data.get("dup_mode"), data.get("dup_threshold")
        if mode in DUP_MODES and isinstance(value, (int, float)):
            return mode, float(value)
    return DEFAULT_DUP_MODE, DEFAULT_DUP_THRESHOLD


def needs_human_thresholds() -> tuple[float, float]:
    """(conf_threshold, top2_threshold) chosen by scripts/tune_needs_human.py on the validation
    split: read from the newest results/needs_human_*.json that has both, else the ASSUMPTION
    constants above."""
    for path in sorted(RESULTS_DIR.glob("needs_human_*.json"), reverse=True):
        try:
            chosen = json.loads(path.read_text(encoding="utf-8")).get("chosen", {})
            conf, top2 = chosen["conf_threshold"], chosen["top2_threshold"]
        except (OSError, ValueError, KeyError, AttributeError):
            continue
        if isinstance(conf, (int, float)) and isinstance(top2, (int, float)):
            return float(conf), float(top2)
    return CONF_THRESHOLD, TOP2_THRESHOLD


def two_problem_config_from_results() -> tuple[float, bool]:
    """(p_sent, split_clauses) from "chosen" in the newest results/needs_human_*.json that has
    p_sent, else (the ASSUMPTION constant P_SENT, False)."""
    for path in sorted(RESULTS_DIR.glob("needs_human_*.json"), reverse=True):
        try:
            chosen = json.loads(path.read_text(encoding="utf-8"))["chosen"]
            value = chosen["p_sent"]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
        if isinstance(value, (int, float)):
            return float(value), bool(chosen.get("split_clauses", False))
    return P_SENT, False


def dup_threshold_from_results() -> float:
    return dup_config_from_results()[1]


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Kural:
    def __init__(self, train_file=TRAIN_FILE, queue_file=QUEUE_FILE, overrides_file=OVERRIDES_FILE,
                 model_cache=MODEL_CACHE, dup_threshold=None):
        self.queue_file = Path(queue_file)
        self.overrides_file = Path(overrides_file)
        self._lock = threading.Lock()  # the API may call from several threads
        self.conf_threshold, self.top2_threshold = needs_human_thresholds()
        self.p_sent, self.split_clauses = two_problem_config_from_results()

        # Summary model (D21): on by default when mlx-lm and the cached weights are there;
        # KURAL_SUMMARY_MODEL=off turns it off. Warm it up now so the first petition is fast.
        # Any problem just means the template / first-sentence summary is used instead.
        try:
            summary_module.enable_default_model()
            summary_module.warm_up()
        except Exception:
            pass

        # 1. Train (or load) the classifier. Real timings: no embedding cache for live petitions.
        self.setup, vectors, records = self._load_or_train(Path(train_file), Path(model_cache))
        self.setup.use_cache = False
        # Load the e5 model now, so the first live petition is not slow (demo safety).
        self.setup.embed(["warm up"])

        # 2. Index past petitions for the duplicate finder.
        # The mode (ward filter, language centering, department filter) and its threshold come
        # from the eval results. The centering is fitted once, on the indexed past petitions; a
        # new petition is centered with the mean of its own detected language.
        self.dup_mode, threshold = dup_config_from_results()
        if dup_threshold is not None:
            threshold = dup_threshold
        self.finder = DuplicateFinder(threshold, **DUP_MODES[self.dup_mode])
        self._records = list(records)
        self._vectors = np.asarray(vectors, dtype=np.float32)
        self.finder.index(self._records, self._vectors)

        # 3. Reload the saved queue (masked text only) so duplicates still see it after a restart.
        self._queue = _read_jsonl(self.queue_file)
        known = {r.id for r in self._records}
        old = [q for q in self._queue if q["id"] not in known]
        if old:
            self.setup.use_cache = True  # restart path: cached vectors are fine here
            vecs = self.setup.embed([q["masked_text"] for q in old])
            self.setup.use_cache = False
            for q, v in zip(old, vecs):
                self._add_to_index(q["id"], q["masked_text"], q["language"], q["department"],
                                   q["urgency"], q.get("ward"), v, rebuild=False)
            self.finder.index(self._records, self._vectors)

    # ------------------------------------------------------------------ training

    def _load_or_train(self, train_file: Path, cache_file: Path):
        # The key changes when the training data, the embedder or the setup changes (D28 hybrid).
        key = _file_sha256(train_file) + "|" + E5_MODEL + "|hybrid-v1"
        if cache_file.exists():
            try:
                saved = joblib.load(cache_file)
                if saved.get("key") == key:
                    return saved["setup"], saved["vectors"], saved["records"]
            except Exception:  # a broken or old cache file is simply retrained
                pass
        records = load_jsonl(train_file)
        setup = HybridE5()  # e5 + rules, translating only unsure petitions (D28)
        texts = [r.text for r in records]
        setup.fit(texts, [r.department for r in records], [r.urgency for r in records])
        vectors = setup.embed(texts)  # comes from the embedding cache: fit just computed them
        # Past petitions keep masked text only, so the cache file holds no unmasked numbers.
        records = [Petition(**{**r.__dict__, "text": mask_pii(r.text)}) for r in records]
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"key": key, "setup": setup, "vectors": vectors, "records": records}, cache_file)
        return setup, vectors, records

    def _add_to_index(self, id, masked_text, language, department, urgency, ward, vector, rebuild=True):
        self._records.append(Petition(id=id, text=masked_text, language=language,
                                      department=department, urgency=urgency, ward=ward or "",
                                      dup_of=None, source="live"))
        self._vectors = np.vstack([self._vectors, np.asarray(vector, dtype=np.float32).reshape(1, -1)])
        if rebuild:
            self.finder.index(self._records, self._vectors)

    # ------------------------------------------------------------------ one petition

    def process(self, text: str, ward=None, id=None) -> dict:
        start = time.perf_counter()
        with self._lock:
            masked = mask_pii(text)  # mask first: nothing below sees or stores the raw text
            language = detect_language(masked)
            vector = self.setup.embed([masked])
            pred = self.setup.predict_with_vectors([masked], vector)[0]

            ranked = sorted(pred["dept_proba"].items(), key=lambda kv: -kv[1])
            top2 = [{"department": d, "prob": round(p, 4)} for d, p in ranked[:2]]
            confidence = ranked[0][1]
            needs_human, why = self._needs_human(confidence, ranked)
            # Two-problem check (multi_issue.py): fragments of the text pointing to two
            # departments. It overrides a plain low-confidence reason because it is more useful
            # to the clerk, and it lists both departments in dept_top2.
            two = two_problem_departments(pred["department"], fragment_predictions(self.setup, masked, self.split_clauses),
                                          self.p_sent)
            if two:
                dept_a, dept_b, prob_b = two
                needs_human, why = True, f"May contain two problems: {dept_a} and {dept_b}"
                top2 = [{"department": dept_a, "prob": round(pred["dept_proba"][dept_a], 4)},
                        {"department": dept_b, "prob": round(prob_b, 4)}]

            summary, method = summarise(masked, language, pred["department"], pred["urgency"],
                                        pred["urgency_reason"])
            petition_id = id or f"p-{datetime.now():%Y%m%d%H%M%S%f}"
            duplicates = [
                {**d, "similarity": round(d["similarity"], 4)}
                # A petition with a ward searches only that ward (a repeat complaint is about
                # the same place); with no ward given there is nothing to filter on, so all
                # wards are searched. Department filter: the PREDICTED department.
                for d in self.finder.find(vector[0], ward, exclude_id=petition_id,
                                          language=language, department=pred["department"])
            ]
            result = {
                "id": petition_id,
                "language": language,
                "department": pred["department"],
                "dept_confidence": round(confidence, 4),
                "dept_top2": top2,
                "urgency": pred["urgency"],
                "urgency_reason": pred["urgency_reason"],
                "summary": summary,
                "duplicates": duplicates,
                "needs_human": needs_human,
                "needs_human_reason": why,
                "masked_text": masked,
                "latency_ms": 0.0,  # filled in below, once everything else is done
                "summary_method": method,
                # "e5", or "translated" when the e5 model was unsure and the department came from
                # the English translation (D28).
                "dept_source": pred.get("dept_source", "e5"),
            }
            self._add_to_index(petition_id, masked, language, pred["department"], pred["urgency"],
                               ward, vector[0])
            result["latency_ms"] = round((time.perf_counter() - start) * 1000, 2)
            self._queue.append({**result, "ward": ward, "created_at": _now(), "status": "pending",
                                "final_department": result["department"],
                                "final_urgency": result["urgency"]})
            _rewrite_jsonl(self.queue_file, self._queue)
        return result

    def _needs_human(self, confidence: float, ranked) -> tuple[bool, str]:
        """Promise 5: low confidence, or a strong second department (likely two problems)."""
        if confidence < self.conf_threshold:
            return True, f"Low confidence ({confidence:.2f}): please check the department"
        (_, _), (second, second_p) = ranked[0], ranked[1]
        if second_p >= self.top2_threshold:
            return True, f"May contain two problems: {ranked[0][0]} and {second}"
        return False, ""

    # ------------------------------------------------------------------ queue and overrides

    def queue(self) -> list[dict]:
        """Critical first, then High, then Normal; newest first inside each level.
        Uses the clerk's final urgency once they have overridden it."""
        newest_first = sorted(self._queue, key=lambda q: q["created_at"], reverse=True)
        return sorted(newest_first, key=lambda q: URGENCY_RANK[q["final_urgency"]])

    def override(self, id: str, clerk: str, department=None, urgency=None, note="") -> dict:
        """Log a clerk's decision (promise 14) and update the queue. With no changes it is a
        plain confirmation. Raises KeyError for an unknown id, ValueError for bad labels."""
        if not clerk or not clerk.strip():
            raise ValueError("clerk name is required")
        if department is not None and department not in DEPARTMENTS:
            raise ValueError(f"unknown department {department!r}")
        if urgency is not None and urgency not in URGENCY:
            raise ValueError(f"unknown urgency {urgency!r}")
        with self._lock:
            entry = next((q for q in self._queue if q["id"] == id), None)
            if entry is None:
                raise KeyError(id)
            new_dept = department or entry["final_department"]
            new_urg = urgency or entry["final_urgency"]
            changed = (new_dept, new_urg) != (entry["department"], entry["urgency"])
            row = {
                "timestamp": _now(), "id": id, "clerk": clerk.strip(), "note": note or "",
                "action": "override" if changed else "confirm",
                "original": {"department": entry["department"], "urgency": entry["urgency"],
                             "dept_confidence": entry["dept_confidence"],
                             "urgency_reason": entry["urgency_reason"]},
                "final": {"department": new_dept, "urgency": new_urg},
            }
            _append_jsonl(self.overrides_file, row)
            entry["final_department"], entry["final_urgency"] = new_dept, new_urg
            entry["status"] = "overridden" if changed else "confirmed"
            _rewrite_jsonl(self.queue_file, self._queue)
        return row
