"""Tests for the duplicate finder and its pair counting, using tiny hand-made vectors
(no model download)."""
import numpy as np
import pytest

from kural.duplicates import (DuplicateFinder, LanguageCentering, assign_folds, count_pairs, cross_validate,
                              evaluate_duplicates, pairs_at, planted_pairs, ranked_hits,
                              returned_pairs, tune_threshold)
from kural.schema import Petition


def rec(id, ward="W01", language="en", dup_of=None, text="a petition"):
    return Petition(id=id, text=text, language=language, department="roads", urgency="Normal",
                    ward=ward, dup_of=dup_of, source="generated")


def unit(*xs):
    v = np.array(xs, dtype=np.float32)
    return v / np.linalg.norm(v)


def vec_with_cosine(c, dim=2):
    """A unit vector whose cosine with (1, 0, 0, ...) is exactly c."""
    v = np.zeros(dim, dtype=np.float32)
    v[0], v[1] = c, np.sqrt(1 - c * c)
    return v


def finder_with(vectors, records, threshold):
    f = DuplicateFinder(threshold)
    f.index(records, np.array(vectors, dtype=np.float32))
    return f


QUERY = unit(1, 0)


def test_threshold_keeps_only_similar_enough():
    records = [rec("a"), rec("b"), rec("c")]
    f = finder_with([vec_with_cosine(0.95), vec_with_cosine(0.80), vec_with_cosine(0.50)],
                    records, threshold=0.70)
    assert [h["id"] for h in f.find(QUERY, "W01")] == ["a", "b"]
    f.threshold = 0.90
    assert [h["id"] for h in f.find(QUERY, "W01")] == ["a"]
    f.threshold = 0.99
    assert f.find(QUERY, "W01") == []


def test_hit_has_the_contract_fields():
    f = finder_with([vec_with_cosine(0.9)], [rec("a", language="ta", text="x" * 200)], 0.5)
    hit = f.find(QUERY, "W01")[0]
    assert set(hit) == {"id", "language", "similarity", "text_snippet"}
    assert hit["language"] == "ta"
    assert hit["similarity"] == pytest.approx(0.9, abs=1e-5)
    assert len(hit["text_snippet"]) <= 80


def test_snippet_masks_phone_numbers():
    f = finder_with([vec_with_cosine(0.9)], [rec("a", text="call 98765 43210 now")], 0.5)
    assert "98765" not in f.find(QUERY, "W01")[0]["text_snippet"]


def test_same_ward_comes_first_even_if_less_similar():
    records = [rec("other_ward_close", ward="W02"), rec("same_ward_far", ward="W01"),
               rec("same_ward_close", ward="W01")]
    f = finder_with([vec_with_cosine(0.99), vec_with_cosine(0.80), vec_with_cosine(0.90)],
                    records, 0.5)
    ids = [h["id"] for h in f.find(QUERY, "W01")]
    assert ids == ["same_ward_close", "same_ward_far", "other_ward_close"]


def test_at_most_three_results():
    records = [rec(f"p{i}") for i in range(5)]
    f = finder_with([vec_with_cosine(0.9 + 0.01 * i) for i in range(5)], records, 0.5)
    assert len(f.find(QUERY, "W01")) == 3


def test_exclude_id_leaves_out_the_query_itself():
    records = [rec("self"), rec("other")]
    f = finder_with([vec_with_cosine(1.0), vec_with_cosine(0.9)], records, 0.5)
    assert [h["id"] for h in f.find(QUERY, "W01", exclude_id="self")] == ["other"]
    assert [h["id"] for h in f.find(QUERY, "W01")] == ["self", "other"]


def test_empty_index_returns_nothing():
    assert DuplicateFinder(0.5).find(QUERY, "W01") == []


# ------------------------------------------------ pair counting

def test_count_pairs_on_a_four_pair_toy_case():
    # Four planted pairs. The finder returns three of them plus one pair that is not planted.
    planted = {frozenset(p) for p in [("a1", "a2"), ("b1", "b2"), ("c1", "c2"), ("d1", "d2")]}
    returned = {frozenset(p) for p in [("a1", "a2"), ("b2", "b1"), ("c1", "c2"), ("x", "y")]}
    c = count_pairs(returned, planted)
    assert (c["tp"], c["fp"], c["fn"]) == (3, 1, 1)
    assert c["precision"] == pytest.approx(0.75)
    assert c["recall"] == pytest.approx(0.75)
    assert c["f1"] == pytest.approx(0.75)


def test_count_pairs_with_nothing_returned_is_zero_not_an_error():
    c = count_pairs(set(), {frozenset(("a", "b"))})
    assert (c["tp"], c["fp"], c["fn"]) == (0, 0, 1)
    assert c["precision"] == 0.0 and c["recall"] == 0.0 and c["f1"] == 0.0


def test_a_pair_found_from_both_sides_counts_once():
    records = [rec("a"), rec("b", dup_of="a")]
    vecs = np.array([vec_with_cosine(1.0), vec_with_cosine(0.95)], dtype=np.float32)
    f = finder_with(vecs, records, 0.5)
    got = returned_pairs(records, f, vecs)  # a finds b and b finds a
    assert got == {frozenset(("a", "b"))}
    assert planted_pairs(records) == got


def test_planted_pairs_ignore_a_dup_of_outside_the_pool():
    assert planted_pairs([rec("b", dup_of="missing")]) == set()


def pair_in_plane(k, c, dim):
    """Two unit vectors with cosine c, living in plane k, so different pairs are orthogonal."""
    a, b = np.zeros(dim, dtype=np.float32), np.zeros(dim, dtype=np.float32)
    a[2 * k] = 1.0
    b[2 * k], b[2 * k + 1] = c, np.sqrt(1 - c * c)
    return a, b


def test_same_ward_only_is_a_hard_filter():
    records = [rec("other_ward", ward="W02"), rec("same_ward", ward="W01")]
    f = finder_with([vec_with_cosine(0.99), vec_with_cosine(0.90)], records, 0.5)
    assert [h["id"] for h in f.find(QUERY, "W01")] == ["same_ward", "other_ward"]
    f.same_ward_only = True
    assert [h["id"] for h in f.find(QUERY, "W01")] == ["same_ward"]
    assert [h["id"] for h in f.find(QUERY, "W03")] == []
    assert DuplicateFinder(0.5, same_ward_only=True).same_ward_only is True


def test_ranked_hits_cut_at_a_threshold_equals_find():
    """The sweep cuts a ranked list instead of searching again; it must give what find() gives."""
    rng = np.random.default_rng(0)
    v = rng.normal(size=(12, 6)).astype(np.float32)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    records = [rec(f"p{i}", ward=f"W0{i % 3}") for i in range(12)]
    for same_ward in (False, True):
        ranked = ranked_hits(records, v, records, v, same_ward, floor=-1.0)
        for t in (-0.2, 0.0, 0.3):
            f = DuplicateFinder(t, same_ward_only=same_ward)
            f.index(records, v)
            assert pairs_at(records, ranked, t) == returned_pairs(records, f, v)


# ------------------------------------------------ 5-fold cross-validation by incident

def toy_corpus(n_pairs=10, n_near=5, seed=0):
    """n_pairs planted pairs (one ward each, 3 cross-language) and n_near near-miss pairs, each
    living in its own plane so different pairs are orthogonal. Pair cosine: planted 0.95,
    near-miss 0.80. Also returns the near-miss id pairs."""
    dim = 2 * (n_pairs + n_near)
    records, vecs, near = [], [], []
    for k in range(n_pairs + n_near):
        planted = k < n_pairs
        c = 0.95 if planted else 0.80
        a, b = pair_in_plane(k, c, dim)
        lang2 = "ta" if planted and k < 3 else "en"
        ward = f"W{k % 4 + 1:02d}"
        records += [rec(f"p{k}a", ward=ward), rec(f"p{k}b", ward=ward, language=lang2,
                                                  dup_of=f"p{k}a" if planted else None)]
        vecs += [a, b]
        if not planted:
            near.append((f"p{k}a", f"p{k}b"))
    return records, np.array(vecs, dtype=np.float32), near


def test_folds_keep_planted_and_near_miss_pairs_together_and_are_reproducible():
    records, _, near = toy_corpus()
    folds = assign_folds(records, near)
    assert set(folds) == {r.id for r in records} and set(folds.values()) == set(range(5))
    for r in records:
        if r.dup_of:
            assert folds[r.id] == folds[r.dup_of]
    for a, b in near:
        assert folds[a] == folds[b]
    sizes = sorted(sum(1 for f in folds.values() if f == i) for i in range(5))
    assert sizes[-1] - sizes[0] <= 2  # similar folds
    assert folds == assign_folds(records, near)


def test_cross_validate_toy_case():
    records, vecs, near = toy_corpus()
    r = cross_validate(records, vecs, near)
    assert len(r["folds"]) == 5
    # planted pairs at 0.95 are found, near-misses at 0.80 are not: a threshold in (0.80, 0.95]
    assert all(0.80 < f["threshold"] <= 0.95 for f in r["folds"])
    p = r["pooled"]
    assert (p["tp"], p["fp"], p["fn"]) == (10, 0, 0)
    assert p["precision"] == p["recall"] == p["f1"] == 1.0
    assert p["n_cross"] == 3 and p["recall_cross"] == 1.0 and p["n_same"] == 7
    assert p["n_near_miss"] == 5 and p["near_miss_false_matches"] == 0
    assert r["mean"]["f1"] == pytest.approx(1.0)
    assert sum(f["n_pairs"] for f in r["folds"]) == 10  # every planted pair held out exactly once


def test_cross_validate_counts_a_missed_pair_and_a_false_near_miss():
    records, vecs, near = toy_corpus()
    # Make one planted pair far apart (cosine 0.5) and one near-miss as close as a duplicate.
    vecs = vecs.copy()
    a, b = pair_in_plane(0, 0.5, vecs.shape[1])
    vecs[0], vecs[1] = a, b
    a, b = pair_in_plane(10, 0.97, vecs.shape[1])
    vecs[20], vecs[21] = a, b
    p = cross_validate(records, vecs, near)["pooled"]
    assert p["fn"] >= 1 and p["recall"] < 1.0
    assert p["recall_cross"] is not None and p["recall_cross"] < 1.0  # pair 0 is cross-language
    assert p["near_miss_false_matches"] >= 1


def test_same_ward_only_ignores_look_alikes_in_other_wards():
    # Two unrelated incidents in different wards with identical vectors: all-wards mode returns
    # them as a (false) pair, same-ward-only mode cannot.
    records = [rec("a1", ward="W01"), rec("a2", ward="W01", dup_of="a1"),
               rec("b1", ward="W02"), rec("b2", ward="W03")]
    v = np.array([[1, 0, 0], [0.95, 0.31225, 0], [0, 1, 0], [0, 1, 0]], dtype=np.float32)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    ranked_all = ranked_hits(records, v, records, v, False)
    ranked_same = ranked_hits(records, v, records, v, True)
    assert frozenset(("b1", "b2")) in pairs_at(records, ranked_all, 0.9)
    assert frozenset(("b1", "b2")) not in pairs_at(records, ranked_same, 0.9)
    assert frozenset(("a1", "a2")) in pairs_at(records, ranked_same, 0.9)
    best, f1 = tune_threshold(records, v, same_ward_only=True)
    assert f1 == 1.0


def test_evaluate_duplicates_reports_both_modes_and_the_deployment_threshold():
    records, vecs, near = toy_corpus()
    m = evaluate_duplicates(records, vecs, near)
    assert m["dup_eval"] == "5-fold by incident" and m["dup_folds"] == 5
    assert set(m["dup_modes"]) == {"all_wards", "same_ward_only", "same_ward_centered",
                                   "same_ward_centered_dept"}
    assert m["dup_dept_source"] == "true dept (upper bound)"  # no predictions were passed
    # All modes score F1 = 1 on this toy set, so the simplest one is chosen.
    assert m["dup_mode"] == "all_wards"
    assert 0.80 < m["dup_threshold"] <= 0.95 and 0.80 < m["dup_threshold_same_ward"] <= 0.95
    assert m["dup_f1"] == m["dup_modes"]["all_wards"]["pooled"]["f1"] == pytest.approx(1.0)
    assert m["dup_recall_cross"] == 1.0 and m["near_miss_false_matches"] == 0


# ---- language centering (D20)

def lang_vectors():
    """Toy 3-d vectors: the first axis is 'language' (+1 for en rows, -1 for ta rows), the other
    two are the topic. Raw, en-water is closer to en-road than to ta-water; centered, the
    language axis is gone and the same-topic pair is closest."""
    en_water, en_road = unit(1, 1, 0.1), unit(1, 0.1, 1)
    ta_water, ta_road = unit(-1, 1, 0.1), unit(-1, 0.1, 1)
    vecs = np.array([en_water, en_road, ta_water, ta_road] * 3, dtype=np.float32)
    return vecs, ["en", "en", "ta", "ta"] * 3


def test_centering_makes_same_topic_other_language_closer_than_same_language_other_topic():
    vecs, langs = lang_vectors()
    raw = vecs[:4] @ vecs[:4].T
    assert raw[0, 1] > raw[0, 2]
    c = LanguageCentering().fit(vecs, langs).transform(vecs[:4], langs[:4])
    assert np.allclose(np.linalg.norm(c, axis=1), 1.0, atol=1e-5)
    sim = c @ c.T
    assert sim[0, 2] > sim[0, 1]


def test_centering_uses_overall_mean_for_a_language_with_few_examples():
    vecs, langs = lang_vectors()
    vecs = np.vstack([vecs, unit(0, 1, 1)[None]])
    cen = LanguageCentering().fit(vecs, langs + ["hi"])  # one Hindi petition only
    assert np.allclose(cen.means["hi"], cen.overall)
    assert not np.allclose(cen.means["en"], cen.overall)
    assert cen.transform(vecs[:1], ["xx"]).shape == (1, 3)  # unseen language: overall mean too


def test_finder_with_centering_ranks_the_other_language_same_topic_first():
    vecs, langs = lang_vectors()
    recs = [Petition(id=f"p{i}", text="t", language=l, department="roads", urgency="Normal",
                     ward="W01", dup_of=None, source="generated") for i, l in enumerate(langs)]
    raw = DuplicateFinder(0.0, same_ward_only=True)
    raw.index(recs, vecs)
    assert raw.find(vecs[0], "W01", exclude_id="p0")[0]["language"] == "en"  # raw: same language wins
    cen = DuplicateFinder(0.0, same_ward_only=True, center_languages=True)
    cen.index(recs, vecs)
    top = cen.find(vecs[0], "W01", exclude_id="p0", language="en")[0]
    assert top["language"] == "ta"  # centered: the Tamil petition about the same topic wins


def test_same_department_filter_and_no_ward_searches_all_wards():
    recs = [rec("a", ward="W01"),
            Petition(id="b", text="t", language="en", department="water_supply",
                     urgency="Normal", ward="W02", dup_of=None, source="generated")]
    vecs = np.array([unit(1, 0), unit(1, 0)], dtype=np.float32)
    f = DuplicateFinder(0.5, same_ward_only=True, same_department=True)
    f.index(recs, vecs)
    assert f.find(QUERY, "W02", department="water_supply")[0]["id"] == "b"
    assert f.find(QUERY, "W02", department="roads") == []
    assert {h["id"] for h in f.find(QUERY, None, department=None)} == {"a", "b"}
