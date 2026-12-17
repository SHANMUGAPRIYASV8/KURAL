"""Sentence embeddings for the MiniLM and e5 setups, with an on-disk cache.

    from kural.embed import encode
    vectors = encode(["no water since morning"], E5_MODEL)   # shape (1, 768), unit length
"""
import hashlib

import numpy as np

# kural.config sets HF_HOME to KURAL/.cache/ (D7). sentence_transformers is imported only
# inside _get_model, after this import, so models are read from and saved to the repo.
from kural.clean import mask_pii
from kural.config import CACHE_DIR

# Embeddings are saved here, one small .npy file per (model, text). Tests point this elsewhere.
CACHE_ROOT = CACHE_DIR / "embeddings"

# Prefix the e5 model card asks for. "query: " is the one meant for symmetric tasks such as
# similarity and classification (both sides of a comparison are queries); "passage: " is for
# documents searched by a query. TODO(verify) against the model card on Hugging Face.
E5_PREFIX = "query: "

_models = {}  # model name -> loaded SentenceTransformer, so each model loads once per process


def _get_model(model_name: str):
    if model_name not in _models:
        from sentence_transformers import SentenceTransformer  # imported late: it is slow
        _models[model_name] = SentenceTransformer(model_name)
    return _models[model_name]


def device_name():
    """Device the loaded model(s) run on, e.g. "mps:0" or "cpu"; None if no model is loaded."""
    names = sorted({str(m.device) for m in _models.values()})
    return ", ".join(names) if names else None


def prepare(text: str, model_name: str) -> str:
    """Mask phone/Aadhaar numbers (SPEC promise 6) and add the e5 prefix when needed."""
    text = mask_pii(text)
    if "e5" in model_name.lower():
        text = E5_PREFIX + text
    return text


def _cache_path(model_name: str, prepared_text: str):
    # The key is the text AFTER masking and prefixing, so changing either invalidates the cache.
    key = hashlib.sha256(prepared_text.encode("utf-8")).hexdigest()
    return CACHE_ROOT / model_name.replace("/", "__") / f"{key}.npy"


def encode(texts: list[str], model_name: str, use_cache: bool = True) -> np.ndarray:
    """Return an (n, dim) float32 array of L2-normalised embeddings, one row per text.

    use_cache=False skips reading and writing the disk cache. The latency test uses it,
    because a cache hit would hide the real cost of running the model.
    """
    prepared = [prepare(t, model_name) for t in texts]
    rows = [None] * len(prepared)

    missing = []  # indices of texts that still need the model
    for i, p in enumerate(prepared):
        path = _cache_path(model_name, p)
        if use_cache and path.exists():
            rows[i] = np.load(path)
        else:
            missing.append(i)

    if missing:
        model = _get_model(model_name)
        # normalize_embeddings=True makes every vector unit length, so the inner product
        # of two vectors is their cosine similarity.
        vecs = model.encode([prepared[i] for i in missing], batch_size=32,
                            normalize_embeddings=True, convert_to_numpy=True,
                            show_progress_bar=False)
        for i, v in zip(missing, vecs):
            v = np.asarray(v, dtype=np.float32)
            rows[i] = v
            if use_cache:
                path = _cache_path(model_name, prepared[i])
                path.parent.mkdir(parents=True, exist_ok=True)
                np.save(path, v)

    if not rows:
        return np.zeros((0, 0), dtype=np.float32)
    return np.vstack(rows).astype(np.float32)
