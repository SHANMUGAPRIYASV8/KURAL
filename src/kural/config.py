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
# D5: the demo must run with Wi-Fi off. Offline mode makes Hugging Face libraries load models from
# .cache/ only and never contact the internet. scripts/prefetch_models.py turns it off to download.
os.environ.setdefault("HF_HUB_OFFLINE", "1")

E5_MODEL = "intfloat/multilingual-e5-base"
MINILM_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

DEPARTMENTS = ["water_supply", "roads", "electricity", "sanitation", "health", "police", "revenue"]
URGENCY = ["Critical", "High", "Normal"]
# "ta_mixed" = Tamil script with English words mixed in. It is a TEST-SET style label (D22),
# so we can report the mixed-language slice separately; detect_language still says "ta" for it.
LANGUAGES = ["en", "ta", "hi", "ta_mixed", "tanglish", "te"]
