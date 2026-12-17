"""Tests for kural.embed. The fast tests use a fake model; the slow ones load the real models
(from KURAL/.cache; downloaded the first time)."""
import numpy as np
import pytest

from kural import embed
from kural.config import E5_MODEL, MINILM_MODEL


class FakeModel:
    """Stands in for SentenceTransformer: records what it was asked to encode."""
    device = "cpu"

    def __init__(self):
        self.seen = []

    def encode(self, texts, **kwargs):
        self.seen.extend(texts)
        # Any fixed non-unit vector per text; encode() must still return unit length because
        # the real model is asked for normalize_embeddings=True. Normalise here to mimic it.
        out = np.array([[len(t), 1.0, 2.0] for t in texts], dtype=np.float32)
        return out / np.linalg.norm(out, axis=1, keepdims=True)


@pytest.fixture
def fake(monkeypatch, tmp_path):
    model = FakeModel()
    monkeypatch.setattr(embed, "_get_model", lambda name: model)
    monkeypatch.setattr(embed, "CACHE_ROOT", tmp_path)
    return model


def test_e5_gets_the_query_prefix_and_minilm_does_not(fake):
    embed.encode(["no water"], E5_MODEL)
    assert fake.seen == ["query: no water"]
    fake.seen.clear()
    embed.encode(["no water"], MINILM_MODEL)
    assert fake.seen == ["no water"]


def test_phone_numbers_are_masked_before_encoding(fake):
    embed.encode(["call 9876543210 now"], MINILM_MODEL)
    assert "9876543210" not in fake.seen[0] and "[PHONE]" in fake.seen[0]


def test_cache_means_the_model_runs_once_per_text(fake):
    first = embed.encode(["a", "b"], MINILM_MODEL)
    assert fake.seen == ["a", "b"]
    again = embed.encode(["b", "a", "c"], MINILM_MODEL)
    assert fake.seen == ["a", "b", "c"]  # only "c" was new
    np.testing.assert_allclose(again[0], first[1])
    np.testing.assert_allclose(again[1], first[0])


def test_use_cache_false_always_runs_the_model(fake):
    embed.encode(["a"], MINILM_MODEL)
    embed.encode(["a"], MINILM_MODEL, use_cache=False)
    assert fake.seen == ["a", "a"]


def test_cache_key_includes_the_prefix(fake):
    # Same text, different model family: must not share a cache entry.
    embed.encode(["a"], MINILM_MODEL)
    embed.encode(["a"], E5_MODEL)
    assert fake.seen == ["a", "query: a"]


@pytest.mark.slow
@pytest.mark.parametrize("model_name,dim", [(MINILM_MODEL, 384), (E5_MODEL, 768)])
def test_real_model_shape_and_unit_length(model_name, dim, tmp_path, monkeypatch):
    monkeypatch.setattr(embed, "CACHE_ROOT", tmp_path)
    v = embed.encode(["no water since morning", "குழாயில் தண்ணீர் வரவில்லை", "सड़क पर गड्ढा"],
                     model_name)
    assert v.shape == (3, dim) and v.dtype == np.float32
    np.testing.assert_allclose(np.linalg.norm(v, axis=1), 1.0, atol=1e-4)
    assert embed.device_name() is not None


@pytest.mark.slow
def test_real_e5_prefix_is_applied(tmp_path, monkeypatch):
    monkeypatch.setattr(embed, "CACHE_ROOT", tmp_path)
    text = "street light not working near the bus stand"
    ours = embed.encode([text], E5_MODEL, use_cache=False)[0]
    model = embed._get_model(E5_MODEL)
    with_prefix = model.encode(["query: " + text], normalize_embeddings=True)[0]
    without = model.encode([text], normalize_embeddings=True)[0]
    np.testing.assert_allclose(ours, with_prefix, atol=1e-4)
    assert not np.allclose(ours, without, atol=1e-4)  # the prefix really changes the vector
