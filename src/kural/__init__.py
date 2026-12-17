"""Kural: offline petition triage engine."""
# Load PyTorch before anything else in the package. On the build Mac, EasyOCR (photo input)
# crashes with a segfault if FAISS or scikit-learn were loaded before torch (found 17 Dec).
# Importing torch here fixes the order for every entry point: dashboard, API, eval, scripts.
import torch  # noqa: F401,E402
