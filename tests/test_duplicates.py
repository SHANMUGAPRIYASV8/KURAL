"""Tests for the duplicate finder and its pair counting, using tiny hand-made vectors
(no model download)."""
import numpy as np
import pytest

from kural.duplicates import (DuplicateFinder, count_pairs, evaluate_duplicates, planted_pairs,
                              returned_pairs)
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


def toy_pool(spec):
    """spec: list of (name, cosine, language_of_second, planted). Returns records and vectors."""
    records, vecs = [], []
    for k, (name, c, lang2, planted) in enumerate(spec):
        a, b = pair_in_plane(k, c, 2 * len(spec))
        records += [rec(f"{name}1", language="en"),
                    rec(f"{name}2", language=lang2, dup_of=f"{name}1" if planted else None)]
        vecs += [a, b]
    return records, np.array(vecs, dtype=np.float32)


def test_evaluate_duplicates_toy_case():
    # Train pool: planted pairs at 0.99 / 0.95 / 0.92 and one near-miss at 0.80, so every
    # threshold from 0.81 to 0.92 gives F1 = 1; the tuner takes the middle of that plateau.
    train, train_v = toy_pool([("a", 0.99, "en", True), ("b", 0.95, "ta", True),
                               ("c", 0.92, "en", True), ("n", 0.80, "en", False)])
    # Eval pool: A found (same-language), B found (cross-language), C missed (cross-language,
    # cosine 0.5), N is a near-miss returned by mistake (cosine 0.97).
    ev, ev_v = toy_pool([("a", 0.99, "en", True), ("b", 0.95, "ta", True),
                         ("c", 0.50, "hi", True), ("n", 0.97, "en", False)])
    m = evaluate_duplicates(train, train_v, ev, ev_v, near_miss_pairs=[("n1", "n2"), ("q", "r")])
    assert 0.80 < m["dup_threshold"] <= 0.92
    assert m["dup_train_f1"] == pytest.approx(1.0)
    assert (m["dup_tp"], m["dup_fp"], m["dup_fn"]) == (2, 1, 1)
    assert m["dup_precision"] == pytest.approx(2 / 3)
    assert m["dup_recall"] == pytest.approx(2 / 3)
    assert m["n_dup_pairs"] == 3 and m["n_dup_cross"] == 2 and m["n_dup_same"] == 1
    assert m["dup_recall_cross"] == pytest.approx(0.5)
    assert m["dup_recall_same"] == pytest.approx(1.0)
    assert m["n_near_miss_in_pool"] == 1  # ("q", "r") is not in the pool and is ignored
    assert m["near_miss_false_matches"] == 1
    # The train pool at the same threshold: three planted pairs found, the near-miss at 0.80
    # is below the threshold, so it is not returned.
    assert m["dup_train_precision"] == pytest.approx(1.0)
    assert m["dup_train_recall"] == pytest.approx(1.0)


def test_evaluate_duplicates_without_planted_pairs_gives_none():
    ev, ev_v = toy_pool([("n", 0.97, "en", False)])
    train, train_v = toy_pool([("a", 0.99, "en", True)])
    m = evaluate_duplicates(train, train_v, ev, ev_v)
    assert m["dup_f1"] is None and m["dup_recall_cross"] is None
    assert m["near_miss_false_matches"] is None
