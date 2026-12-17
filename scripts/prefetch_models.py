"""Download every model Kural needs into the repo's .cache/ folder, once, while online.
After this, the demo runs with Wi-Fi off (D5). Run: uv run python scripts/prefetch_models.py

Downloads (sizes measured on the build Mac): multilingual-e5-base ~1.1 GB, MiniLM ~0.4 GB,
EasyOCR ta+en ~0.3 GB (craft 83 MB + tamil 215 MB), gemma-3-4b-it-4bit ~3.2 GB (summary model, Apple Silicon only, needs `uv sync --extra summary`)."""
import os

os.environ["HF_HUB_OFFLINE"] = "0"  # this script is the one place that may go online (kural.config defaults to offline)
import kural.config  # noqa: E402,F401  (sets HF_HOME to <repo>/.cache/huggingface before any download)
from huggingface_hub import snapshot_download  # noqa: E402

from kural.config import E5_MODEL, MINILM_MODEL  # noqa: E402

SUMMARY_MODEL = "mlx-community/gemma-3-4b-it-4bit"  # D21

# Only the files sentence-transformers / mlx-lm actually load. Without this filter the e5 and
# MiniLM repos also bring ONNX and OpenVINO copies of the model (several GB we never use).
WANTED = ["*.json", "*.safetensors", "*.model", "*.txt", "1_Pooling/*", "*.jinja", "README.md"]  # README = model card, holds the licence

for name in (E5_MODEL, MINILM_MODEL, SUMMARY_MODEL):
    print(f"downloading {name} ...", flush=True)
    path = snapshot_download(name, allow_patterns=WANTED)
    print(f"  ok: {path}")
# EasyOCR Tamil + English models for photo/scan input (D19). Goes to .cache/easyocr, not Hugging Face.
print("downloading EasyOCR Tamil + English models ...", flush=True)
from kural.ocr import get_reader  # noqa: E402

get_reader(download=True)
print("  ok: .cache/easyocr")
print("All models are in .cache/ (huggingface and easyocr). You can now turn Wi-Fi off.")
