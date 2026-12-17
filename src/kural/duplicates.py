"""Duplicate finder: cosine search over earlier petitions, same ward first (SPEC pipeline),
plus the measurement of how well it finds the planted duplicate pairs.

Vectors must be L2-normalised, so the inner product of two vectors is their cosine similarity.
"""
import faiss
import numpy as np

from kural.clean import mask_pii

MAX_RESULTS = 3
SNIPPET_CHARS = 80
# 0.30 to 0.99 in steps of 0.01. TF-IDF similarities are low, e5 similarities are high,
# so one range has to cover both.
THRESHOLDS = [round(0.30 + 0.01 * i, 2) for i in range(70)]


class DuplicateFinder:
    def __init__(self, threshold: float, max_results: int = MAX_RESULTS):
        self.threshold = threshold  # a plain attribute: the tuning sweep changes it
        self.max_results = max_results
        self.records = []
        self.index_ = None

    def index(self, records, vectors) -> None:
        """records: Petition objects; vectors: (n, dim) float32, row i belongs to records[i]."""
        vectors = np.ascontiguousarray(vectors, dtype=np.float32)
        self.records = list(records)
        self.index_ = faiss.IndexFlatIP(vectors.shape[1])  # exact inner-product search
        self.index_.add(vectors)

    def find(self, vector, ward, exclude_id=None) -> list[dict]:
        """Earlier petitions whose similarity is at least the threshold.

        Same-ward matches come first, then other wards; inside each group the most similar
        first; at most max_results. exclude_id leaves one petition out (the query itself).
        """
        if self.index_ is None or not self.records:
            return []
        q = np.ascontiguousarray(vector, dtype=np.float32).reshape(1, -1)
        # Ask for every row: the pool is a few hundred petitions, so this is cheap and exact.
        sims, ids = self.index_.search(q, len(self.records))
        hits = []
        for sim, i in zip(sims[0], ids[0]):
            rec = self.records[i]
            if rec.id == exclude_id or sim < self.threshold:
                continue
            hits.append((rec.ward != ward, -float(sim), rec))  # False sorts before True
        hits.sort(key=lambda h: (h[0], h[1]))
        return [
            {"id": rec.id, "language": rec.language, "similarity": -neg_sim,
             "text_snippet": mask_pii(rec.text)[:SNIPPET_CHARS]}
            for _, neg_sim, rec in hits[: self.max_results]
        ]


# ---------------------------------------------------------------- measurement

def planted_pairs(records) -> set:
    """Unordered pairs {id, dup_of} where both petitions are in `records`."""
    ids = {r.id for r in records}
    return {frozenset((r.id, r.dup_of)) for r in records if r.dup_of and r.dup_of in ids}


def returned_pairs(records, finder: DuplicateFinder, vectors) -> set:
    """Ask the finder about every petition in the pool (it searches all OTHER petitions of
    the pool) and collect each returned (query, match) as an unordered pair."""
    pairs = set()
    for r, v in zip(records, vectors):
        for hit in finder.find(v, r.ward, exclude_id=r.id):
            pairs.add(frozenset((r.id, hit["id"])))
    return pairs


def count_pairs(returned: set, planted: set) -> dict:
    """Pair-level counts, each unordered pair counted once:
    TP = planted pair that was returned; FP = returned pair that is not planted;
    FN = planted pair that was not returned.
    Precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = harmonic mean. A ratio with a zero
    denominator is reported as 0.0, so the threshold sweep always has a number to compare."""
    tp = len(returned & planted)
    fp = len(returned - planted)
    fn = len(planted - returned)
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": p, "recall": r, "f1": f1}


def tune_threshold(records, vectors, thresholds=THRESHOLDS):
    """Sweep thresholds on one pool and return (best threshold, F1 at it).

    When several thresholds tie for the best F1 (a plateau), take the middle one: it is
    less likely to sit on the edge of the plateau than the first or the last."""
    planted = planted_pairs(records)
    finder = DuplicateFinder(thresholds[0])
    finder.index(records, vectors)
    scores = []
    for t in thresholds:
        finder.threshold = t
        scores.append(count_pairs(returned_pairs(records, finder, vectors), planted)["f1"])
    best = max(scores)
    tied = [t for t, s in zip(thresholds, scores) if s == best]
    return tied[len(tied) // 2], best


def _recall_of(group: set, returned: set):
    """Share of the planted pairs in `group` that were returned; None if the group is empty."""
    return len(group & returned) / len(group) if group else None


def score_pool(records, vectors, threshold, near_miss_pairs=None) -> dict:
    """Score one pool (train or eval) at a fixed threshold. See evaluate_duplicates."""
    finder = DuplicateFinder(threshold)
    finder.index(records, vectors)
    returned = returned_pairs(records, finder, vectors)
    planted = planted_pairs(records)
    counts = count_pairs(returned, planted)

    lang = {r.id: r.language for r in records}
    cross = {p for p in planted if len({lang[i] for i in p}) == 2}
    same = planted - cross

    near = {frozenset(p) for p in (near_miss_pairs or []) if all(i in lang for i in p)}
    return {
        "precision": counts["precision"] if planted else None,
        "recall": counts["recall"] if planted else None,
        "f1": counts["f1"] if planted else None,
        "tp": counts["tp"], "fp": counts["fp"], "fn": counts["fn"],
        "recall_cross": _recall_of(cross, returned),
        "recall_same": _recall_of(same, returned),
        "n_pairs": len(planted), "n_cross": len(cross), "n_same": len(same),
        "n_near_miss_in_pool": len(near),
        "near_miss_false_matches": len(near & returned) if near_miss_pairs is not None else None,
    }


def evaluate_duplicates(train_records, train_vectors, eval_records, eval_vectors,
                        near_miss_pairs=None) -> dict:
    """Tune the threshold on the TRAIN pool, then report on the EVAL pool at that threshold.

    For each query petition the finder searches all OTHER petitions in its own pool (train
    pool or eval pool). That is fair because eval.split_val keeps a duplicate and its
    original on the same side. A returned (query, match) counts as one unordered pair.
    TP, FP, FN, precision, recall and F1 are defined in count_pairs.

    Also reported: recall on cross-language vs same-language planted pairs, and how many
    near-miss pairs (same ward and department, different problem; see generate.py) the
    finder wrongly returned. near_miss_pairs is a list of (id, id); only those with both
    petitions in the pool are counted, because the split does not keep them together. The
    eval pool holds few of them, so the same counts are also given for the train pool
    (at the same threshold) as a larger, but tuned-on, sample.
    """
    threshold, train_f1 = tune_threshold(train_records, train_vectors)
    ev = score_pool(eval_records, eval_vectors, threshold, near_miss_pairs)
    tr = score_pool(train_records, train_vectors, threshold, near_miss_pairs)
    return {
        "dup_threshold": threshold,
        "dup_train_f1": train_f1,
        "dup_precision": ev["precision"], "dup_recall": ev["recall"], "dup_f1": ev["f1"],
        "dup_tp": ev["tp"], "dup_fp": ev["fp"], "dup_fn": ev["fn"],
        "dup_recall_cross": ev["recall_cross"], "dup_recall_same": ev["recall_same"],
        "n_dup_pairs": ev["n_pairs"], "n_dup_cross": ev["n_cross"], "n_dup_same": ev["n_same"],
        "n_near_miss_in_pool": ev["n_near_miss_in_pool"],
        "near_miss_false_matches": ev["near_miss_false_matches"],
        # The same threshold applied to the train pool it was tuned on.
        "dup_train_precision": tr["precision"], "dup_train_recall": tr["recall"],
        "n_near_miss_in_train_pool": tr["n_near_miss_in_pool"],
        "near_miss_false_matches_train": tr["near_miss_false_matches"],
    }
