"""Paths, model ids and label lists shared by every module."""
import os
from pathlib import Path

# Repo root = two levels above this file (KURAL/src/kural/config.py).
REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
CACHE_DIR = REPO_ROOT / ".cache"

# D7: keep model downloads inside the repo. This must run before anything imports
# Hugging Face libraries, so import kural.config first. setdefault lets a user override it.
os.environ.setdefault("HF_HOME", str(CACHE_DIR / "huggingface"))

E5_MODEL = "intfloat/multilingual-e5-base"
MINILM_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

DEPARTMENTS = ["water_supply", "roads", "electricity", "sanitation", "health", "police", "revenue"]
URGENCY = ["Critical", "High", "Normal"]
LANGUAGES = ["en", "ta", "hi", "tanglish", "te"]
