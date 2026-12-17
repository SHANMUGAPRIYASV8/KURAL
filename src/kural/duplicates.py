"""Duplicate finder: cosine search over earlier petitions, same ward first (SPEC pipeline),
plus the measurement of how well it finds the planted duplicate pairs.

Vectors must be L2-normalised, so the inner product of two vectors is their cosine similarity.
"""
import random

import faiss
import numpy as np

from kural.clean import mask_pii

MAX_RESULTS = 3
SNIPPET_CHARS = 80
# 0.05 to 0.99 in steps of 0.01. TF-IDF similarities are low, e5 similarities are high, and
# language-centered similarities (see LanguageCentering) sit near 0 for unrelated petitions,
# so one range has to cover all three.
THRESHOLDS = [round(0.05 + 0.01 * i, 2) for i in range(95)]

# A language needs at least this many petitions before its own mean vector is trusted.
MIN_LANGUAGE_EXAMPLES = 5

# The search modes the eval compares and the pipeline can run, simplest first.
# same_ward_only: only petitions of the same ward can match (a repeat complaint is about the
#   same place). center_languages: remove the "which language" signal (LanguageCentering).
# same_department: only petitions of the same (predicted) department can match.
DUP_MODES = {
    "all_wards": {"same_ward_only": False, "center_languages": False, "same_department": False},
    "same_ward_only": {"same_ward_only": True, "center_languages": False, "same_department": False},
    "same_ward_centered": {"same_ward_only": True, "center_languages": True, "same_department": False},
    "same_ward_centered_dept": {"same_ward_only": True, "center_languages": True, "same_department": True},
}


def _normalise(v):
    """Scale every row to length 1 (a zero row stays zero), so inner product = cosine."""
    norms = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(norms == 0, 1.0, norms)


class LanguageCentering:
    """Remove the "which language is this" signal from the vectors.

    In words you can say to a judge: e5 vectors carry a strong "which language is this" signal;
    subtracting each language's average vector removes most of it, so a Tamil and an English
    description of the same problem end up close. Without this, two English petitions about
    different problems look more alike than a Tamil and an English petition about the same one.

    fit() stores one mean vector per language; transform() subtracts the matching mean from each
    vector and scales it back to length 1. Plain numpy, no model.
    """

    def __init__(self):
        self.means = {}
        self.overall = None

    def fit(self, vectors, languages):
        vectors = np.asarray(vectors, dtype=np.float32)
        languages = np.asarray(languages)
        self.overall = vectors.mean(axis=0)
        self.means = {}
        for lang in set(languages.tolist()):
            rows = vectors[languages == lang]
            # A mean of only a few petitions is mostly their topic, not their language, and
            # subtracting it would erase real content. Too few examples: use the overall mean.
            self.means[lang] = rows.mean(axis=0) if len(rows) >= MIN_LANGUAGE_EXAMPLES else self.overall
        return self

    def transform(self, vectors, languages):
        """vectors: (n, dim); languages: n labels. A language never seen in fit() uses the
        overall mean."""
        vectors = np.asarray(vectors, dtype=np.float32)
        means = np.stack([self.means.get(lang, self.overall) for lang in languages])
        return _normalise(vectors - means).astype(np.float32)


class DuplicateFinder:
    def __init__(self, threshold: float, max_results: int = MAX_RESULTS,
                 same_ward_only: bool = False, center_languages: bool = False,
                 same_department: bool = False):
        self.threshold = threshold  # a plain attribute: the tuning sweep changes it
        self.max_results = max_results
        # True = hard filter: only petitions of the SAME ward can match. In a real office a
        # repeat complaint is about the same place. False = all wards, same ward listed first.
        self.same_ward_only = same_ward_only
        # True = compare language-centered vectors (see LanguageCentering).
        self.center_languages = center_languages
        # True = only petitions of the same department can match (the query's department is
        # given to find(); without one, no department filter is applied).
        self.same_department = same_department
        self.centering = None
        self.records = []
        self.index_ = None

    def index(self, records, vectors, centering=None) -> None:
        """records: Petition objects; vectors: (n, dim) float32, row i belongs to records[i].

        With center_languages, the centering is fitted on these vectors the first time, or taken
        from `centering` (the eval passes one fitted on the tuning folds only). Later index()
        calls (the pipeline adds live petitions) keep the first centering, so old and new
        petitions are compared on the same footing."""
        vectors = np.ascontiguousarray(vectors, dtype=np.float32)
        self.records = list(records)
        if self.center_languages:
            if centering is not None:
                self.centering = centering
            elif self.centering is None:
                self.centering = LanguageCentering().fit(vectors, [r.language for r in records])
            vectors = self.centering.transform(vectors, [r.language for r in records])
        self.index_ = faiss.IndexFlatIP(vectors.shape[1])  # exact inner-product search
        self.index_.add(np.ascontiguousarray(vectors, dtype=np.float32))

    def find(self, vector, ward, exclude_id=None, language=None, department=None) -> list[dict]:
        """Earlier petitions whose similarity is at least the threshold.

        Same-ward matches come first, then other wards (none, if same_ward_only; with no ward
        given there is nothing to filter on, so all wards are searched); inside each group the
        most similar first; at most max_results. exclude_id leaves one petition out (the query
        itself). language: the query's language, used to pick the mean to subtract when
        centering (None = the overall mean). department: the query's department, used only
        when same_department is on.
        """
        if self.index_ is None or not self.records:
            return []
        q = np.ascontiguousarray(vector, dtype=np.float32).reshape(1, -1)
        if self.center_languages:
            q = self.centering.transform(q, [language])
        # Ask for every row: the pool is a few hundred petitions, so this is cheap and exact.
        sims, ids = self.index_.search(q, len(self.records))
        hits = []
        for sim, i in zip(sims[0], ids[0]):
            rec = self.records[i]
            if rec.id == exclude_id or sim < self.threshold:
                continue
            if self.same_ward_only and ward and rec.ward != ward:
                continue
            if self.same_department and department and rec.department != department:
                continue
            hits.append((rec.ward != ward, -float(sim), rec))  # False sorts before True
        hits.sort(key=lambda h: (h[0], h[1]))
        return [
            {"id": rec.id, "language": rec.language, "similarity": -neg_sim,
             "text_snippet": mask_pii(rec.text)[:SNIPPET_CHARS]}
            for _, neg_sim, rec in hits[: self.max_results]
        ]


# ---------------------------------------------------------------- measurement
#
# How we measure (docs/EVAL.md copies the numbers, never this text):
#   * A "planted pair" is two petitions about the SAME incident (generate.py): they have
#     dup_of set. Near-miss pairs are two petitions that look alike but are DIFFERENT incidents.
#   * 5-fold cross-validation over ALL generated petitions, with folds made of whole incidents
#     (see assign_folds), so the two halves of a planted pair are never split between a tuning
#     fold and the held-out fold.
#   * For each held-out fold: the threshold is tuned on the other 4 folds only; then every
#     held-out petition is used as a query against ALL petitions of the file (as in an office
#     that has seen every earlier petition), and the returned pairs are counted.
#   * Run in two modes: all wards (same ward listed first) and same ward only.

N_FOLDS = 5
FOLD_SEED = 42


def planted_pairs(records) -> set:
    """Unordered pairs {id, dup_of} where both petitions are in `records`."""
    ids = {r.id for r in records}
    return {frozenset((r.id, r.dup_of)) for r in records if r.dup_of and r.dup_of in ids}


def returned_pairs(records, finder: DuplicateFinder, vectors) -> set:
    """Ask the finder about every petition in the pool (it searches all OTHER petitions of
    the pool) and collect each returned (query, match) as an unordered pair."""
    pairs = set()
    for r, v in zip(records, vectors):
        for hit in finder.find(v, r.ward, exclude_id=r.id, language=r.language,
                               department=r.department):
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
    return {"tp": tp, "fp": fp, "fn": fn, **_prf(tp, fp, fn)}


def _prf(tp, fp, fn) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": p, "recall": r, "f1": f1}


def ranked_hits(queries, query_vectors, pool, pool_vectors, same_ward_only=False,
                floor=THRESHOLDS[0], center_languages=False, same_department=False,
                centering=None, query_departments=None):
    """For each query, every petition of the pool with similarity >= floor, in exactly the order
    DuplicateFinder.find would give them (same ward first, then most similar). The sweep over
    thresholds then only has to cut this list, instead of searching again for every threshold.

    centering: a LanguageCentering fitted by the caller (the eval fits it on the tuning folds
    only); None = fit on the pool. query_departments: {query id: department} to use for the
    same-department filter (the eval passes the classifier's PREDICTED department, as the live
    pipeline has no true one); None = each query's own department."""
    finder = DuplicateFinder(floor, max_results=len(pool), same_ward_only=same_ward_only,
                             center_languages=center_languages, same_department=same_department)
    finder.index(pool, pool_vectors, centering=centering)
    qdep = query_departments or {}
    return [[(h["id"], h["similarity"]) for h in
             finder.find(v, q.ward, exclude_id=q.id, language=q.language,
                         department=qdep.get(q.id, q.department))]
            for q, v in zip(queries, query_vectors)]


def pairs_at(queries, ranked, threshold, max_results=MAX_RESULTS) -> set:
    """The pairs find() would return at `threshold`: keep hits >= threshold, first max_results."""
    pairs = set()
    for q, hits in zip(queries, ranked):
        kept = [hid for hid, sim in hits if sim >= threshold][:max_results]
        pairs.update(frozenset((q.id, hid)) for hid in kept)
    return pairs


def tune_threshold(records, vectors, thresholds=THRESHOLDS, same_ward_only=False,
                   center_languages=False, same_department=False, query_departments=None):
    """Sweep thresholds on one pool and return (best threshold, F1 at it).

    Every petition of the pool is a query against all the others in the pool. When several
    thresholds tie for the best F1 (a plateau), take the middle one: it is less likely to sit
    on the edge of the plateau than the first or the last."""
    planted = planted_pairs(records)
    ranked = ranked_hits(records, vectors, records, vectors, same_ward_only, floor=min(thresholds),
                         center_languages=center_languages, same_department=same_department,
                         query_departments=query_departments)
    scores = [count_pairs(pairs_at(records, ranked, t), planted)["f1"] for t in thresholds]
    best = max(scores)
    tied = [t for t, s in zip(thresholds, scores) if s == best]
    return tied[len(tied) // 2], best


def assign_folds(records, near_miss_pairs=None, k=N_FOLDS, seed=FOLD_SEED) -> dict:
    """Split the petitions into k folds, one whole incident group at a time. Returns {id: fold}.

    A group is a planted duplicate pair (two petitions, one incident) or a near-miss pair, or a
    single petition. Both halves of a planted pair stay together, so no fold is tuned on one
    half and tested on the other. Near-miss pairs stay together too, so every near-miss pair can
    be checked in the fold that holds it (they are different incidents; this only decides where
    they are measured). Groups are dealt out, planted pairs first (cross-language before
    same-language), always to the smallest fold, so each fold gets a similar mix."""
    parent = {r.id: r.id for r in records}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    lang = {r.id: r.language for r in records}
    kind = {}  # root id -> "cross" | "same" | "near" | "single", set below
    links = [(r.id, r.dup_of, "dup") for r in records if r.dup_of in parent]
    links += [(a, b, "near") for a, b in (near_miss_pairs or []) if a in parent and b in parent]
    for a, b, _ in links:
        parent[root(a)] = root(b)
    members = {}
    for r in records:
        members.setdefault(root(r.id), []).append(r.id)
    for a, b, how in links:
        if how == "dup":
            kind[root(a)] = "cross" if lang[a] != lang[b] else "same"
        else:
            kind.setdefault(root(a), "near")

    rng = random.Random(seed)
    sizes = [0] * k
    fold_of = {}
    for want in ["cross", "same", "near", "single"]:
        groups = sorted(g for g in members if kind.get(g, "single") == want)  # sorted: reproducible
        rng.shuffle(groups)
        for g in groups:
            f = min(range(k), key=lambda i: (sizes[i], i))
            sizes[f] += len(members[g])
            for pid in members[g]:
                fold_of[pid] = f
    return fold_of


def cross_validate(records, vectors, near_miss_pairs=None, same_ward_only=False,
                   k=N_FOLDS, seed=FOLD_SEED, center_languages=False, same_department=False,
                   query_departments=None) -> dict:
    """5-fold cross-validation of the duplicate finder, folds grouped by incident.

    For each fold: tune the threshold on the other k-1 folds (queries and candidates both
    drawn from those folds only), then score the held-out fold: each held-out petition is a
    query against ALL petitions. TP / FP / FN are counted on unordered pairs (count_pairs).
    Returns the per-fold numbers, their mean, and the pooled counts.

    Pooled = counts added over the k folds (planted pairs are in exactly one fold, so TP and
    FN simply add; a false pair found from two different folds is counted once). The mean is
    the average of the per-fold precision / recall / F1.
    near_miss: pairs that look alike but are different incidents; "false matches" are those
    returned as duplicates. Recall is also split into cross-language and same-language pairs.

    center_languages: the language means are fitted on the 4 tuning folds only (no peeking at the
    held-out fold), then used for the held-out queries and for all candidates.
    same_department: a candidate must have the query's department; candidates carry their
    recorded department, queries use query_departments {id: department} (the classifier's
    prediction) when given, else their recorded one."""
    vectors = np.ascontiguousarray(vectors, dtype=np.float32)
    fold_of = assign_folds(records, near_miss_pairs, k, seed)
    lang = {r.id: r.language for r in records}
    near_all = {frozenset(p) for p in (near_miss_pairs or [])}
    folds, pooled_fp = [], set()
    tot = {"tp": 0, "fn": 0, "tp_cross": 0, "n_cross": 0, "tp_same": 0, "n_same": 0,
           "near_returned": 0, "n_near": 0}
    for f in range(k):
        train_idx = [i for i, r in enumerate(records) if fold_of[r.id] != f]
        held_idx = [i for i, r in enumerate(records) if fold_of[r.id] == f]
        train = [records[i] for i in train_idx]
        held = [records[i] for i in held_idx]
        threshold, train_f1 = tune_threshold(train, vectors[train_idx], same_ward_only=same_ward_only,
                                             center_languages=center_languages,
                                             same_department=same_department,
                                             query_departments=query_departments)
        centering = None
        if center_languages:  # fitted on the tuning folds only
            centering = LanguageCentering().fit(vectors[train_idx], [r.language for r in train])

        ranked = ranked_hits(held, vectors[held_idx], records, vectors, same_ward_only,
                             center_languages=center_languages, same_department=same_department,
                             centering=centering, query_departments=query_departments)
        returned = pairs_at(held, ranked, threshold)
        planted = planted_pairs(held)
        c = count_pairs(returned, planted)
        cross = {p for p in planted if len({lang[i] for i in p}) == 2}
        same = planted - cross
        near = {p for p in near_all if all(fold_of.get(i) == f for i in p)}

        folds.append({
            "fold": f, "threshold": threshold, "tune_f1": train_f1,
            "n_petitions": len(held), "n_pairs": len(planted),
            "tp": c["tp"], "fp": c["fp"], "fn": c["fn"],
            "precision": c["precision"], "recall": c["recall"], "f1": c["f1"],
            "n_cross": len(cross), "tp_cross": len(cross & returned),
            "n_same": len(same), "tp_same": len(same & returned),
            "n_near_miss": len(near), "near_miss_false_matches": len(near & returned),
        })
        pooled_fp |= returned - planted
        tot["tp"] += c["tp"]
        tot["fn"] += c["fn"]
        tot["tp_cross"] += len(cross & returned)
        tot["n_cross"] += len(cross)
        tot["tp_same"] += len(same & returned)
        tot["n_same"] += len(same)
        tot["near_returned"] += len(near & returned)
        tot["n_near"] += len(near)

    def ratio(a, b):
        return a / b if b else None

    pooled = {"tp": tot["tp"], "fp": len(pooled_fp), "fn": tot["fn"],
              **_prf(tot["tp"], len(pooled_fp), tot["fn"]),
              "recall_cross": ratio(tot["tp_cross"], tot["n_cross"]),
              "recall_same": ratio(tot["tp_same"], tot["n_same"]),
              "n_cross": tot["n_cross"], "n_same": tot["n_same"],
              "near_miss_false_matches": tot["near_returned"], "n_near_miss": tot["n_near"]}
    mean = {m: float(np.mean([x[m] for x in folds])) for m in ("precision", "recall", "f1")}
    mean["threshold"] = float(np.mean([x["threshold"] for x in folds]))
    return {"same_ward_only": same_ward_only, "center_languages": center_languages,
            "same_department": same_department, "folds": folds, "mean": mean, "pooled": pooled}


def choose_mode(modes: dict, margin=0.02) -> str:
    """The mode to run in production: the SIMPLEST one (order of DUP_MODES) whose pooled F1 is
    within `margin` of the best pooled F1. Simpler = fewer filters to explain and to get wrong."""
    best = max(m["pooled"]["f1"] for m in modes.values())
    return next(name for name in DUP_MODES
                if name in modes and modes[name]["pooled"]["f1"] >= best - margin)


def evaluate_duplicates(records, vectors, near_miss_pairs=None, k=N_FOLDS,
                        predicted_departments=None) -> dict:
    """The duplicate block of every eval result: 5-fold by incident, in every mode of DUP_MODES.

    records: ALL generated petitions; vectors: one L2-normalised row each (the setup's embed).
    near_miss_pairs: list of (id, id) of look-alike but different incidents, or None.
    predicted_departments: {id: department} from the setup's classifier. The same-department
    mode uses it for the QUERY (the live pipeline has no true department); candidates keep
    their recorded department. If None, the true department is used for the query too, which
    is an upper bound (reported as such in "dup_dept_source").
    Keys of the result:
      dup_eval            "5-fold by incident"
      dup_modes           {mode name: cross_validate(...)} for every mode in DUP_MODES
      dup_mode            the chosen production mode (choose_mode)
      dup_threshold       the threshold tuned on ALL petitions for dup_mode; the value the live
                          pipeline loads. It is NOT an evaluation number: the CV thresholds in
                          dup_modes are.
      dup_thresholds      the same for every mode
      dup_threshold_same_ward   same-ward-only, raw (kept from the earlier results format)
      dup_dept_source     "predicted" or "true dept (upper bound)"
      dup_precision, dup_recall, dup_f1, dup_recall_cross, dup_recall_same,
      near_miss_false_matches   shortcuts to the pooled numbers of the CHOSEN mode
    """
    vectors = np.ascontiguousarray(vectors, dtype=np.float32)
    modes, thresholds = {}, {}
    for name, opts in DUP_MODES.items():
        modes[name] = cross_validate(records, vectors, near_miss_pairs, k=k,
                                     query_departments=predicted_departments, **opts)
        thresholds[name] = tune_threshold(records, vectors, query_departments=predicted_departments,
                                          **opts)[0]
    chosen = choose_mode(modes)
    pooled = modes[chosen]["pooled"]
    return {
        "dup_eval": f"{k}-fold by incident",
        "dup_folds": k,
        "dup_modes": modes,
        "dup_mode": chosen,
        "dup_threshold": thresholds[chosen],
        "dup_thresholds": thresholds,
        "dup_threshold_same_ward": thresholds["same_ward_only"],
        "dup_dept_source": "predicted" if predicted_departments else "true dept (upper bound)",
        "dup_precision": pooled["precision"], "dup_recall": pooled["recall"],
        "dup_f1": pooled["f1"],
        "dup_recall_cross": pooled["recall_cross"], "dup_recall_same": pooled["recall_same"],
        "near_miss_false_matches": pooled["near_miss_false_matches"],
    }
