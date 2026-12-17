"""Offline OCR for photos / scans of petitions (D19, D29).

Two readers:
- image_to_text: EasyOCR, PRINTED Tamil + English.
- handwriting_to_text: the vision part of our local Gemma 3 4B (same downloaded weights as the
  summaries, D21; run with mlx-vlm on Apple Silicon), for HANDWRITTEN ENGLISH (D29). Tamil
  handwriting is not reliable with either reader and must not be claimed.

Limits, stated honestly:
- Printed reader: no handwriting.
- Tamil + English only: EasyOCR cannot put Tamil and Hindi in one reader, so Hindi images are not supported.
- Tanglish (Tamil typed in English letters) is just Latin letters, so the English reader handles it.
- OCR makes mistakes; the dashboard shows the text in an editable box so the clerk fixes it before triage.

The models live in .cache/easyocr (D7). At runtime download_enabled=False, so nothing goes online (D5).
scripts/prefetch_models.py is the one place that downloads them.
"""
import io
import time

from kural.config import CACHE_DIR

EASYOCR_DIR = CACHE_DIR / "easyocr"
OCR_LANGUAGES = ["ta", "en"]

TAMIL_TAIL = "வஷஸஹாிீுூெேைொோௌ்"  # see the workaround in get_reader

_reader = None  # loaded once, on first use (loading takes seconds, so not at import time)


def get_reader(download: bool = False):
    """Return the shared EasyOCR reader. download=True is only for scripts/prefetch_models.py."""
    global _reader
    if _reader is None:
        import easyocr  # imported here: it pulls in torch, which is slow to import
        from easyocr.config import recognition_models

        # Workaround for easyocr 1.7.2: its Tamil character list stops at "ழ" and lacks the last 16
        # characters (வ ஷ ஸ ஹ and the vowel signs ா ி ீ ு ூ ெ ே ை ொ ோ ௌ ்), while the downloaded
        # tamil.pth (md5 matches the library's own config) has 142 output characters, so loading fails
        # with a "size mismatch" error. We append the missing characters in the order of the library's
        # own character/ta_char.txt. ASSUMPTION: that is the training order; the benchmark confirms it.
        tamil = recognition_models["gen1"]["tamil_g1"]
        if not tamil["characters"].endswith(TAMIL_TAIL):
            tamil["characters"] += TAMIL_TAIL

        EASYOCR_DIR.mkdir(parents=True, exist_ok=True)
        _reader = easyocr.Reader(
            OCR_LANGUAGES,
            gpu=False,  # CPU: predictable on any demo laptop
            model_storage_directory=str(EASYOCR_DIR),
            user_network_directory=str(EASYOCR_DIR / "user_network"),
            download_enabled=download,
            verbose=False,
        )
    return _reader


def image_to_text(image_bytes: bytes) -> tuple[str, float, float]:
    """OCR one image (png/jpg bytes). Returns (text, mean_confidence 0..1, seconds).

    paragraph=False gives one box per text line with its own confidence. We sort the boxes
    top-to-bottom, then left-to-right, and join the lines with spaces (a petition is prose).
    """
    import numpy as np
    from PIL import Image

    start = time.perf_counter()
    image = np.array(Image.open(io.BytesIO(image_bytes)).convert("RGB"))
    boxes = get_reader().readtext(image)  # each item: (corner points, text, confidence)
    # Reading order: bucket boxes into lines by their vertical centre, then sort each line left to right.
    heights = [max(p[1] for p in b[0]) - min(p[1] for p in b[0]) for b in boxes]
    line_height = (sorted(heights)[len(heights) // 2] if heights else 1) or 1

    def key(b):
        centre_y = sum(p[1] for p in b[0]) / 4
        left_x = min(p[0] for p in b[0])
        return (round(centre_y / line_height), left_x)

    boxes = sorted(boxes, key=key)
    text = " ".join(b[1].strip() for b in boxes if b[1].strip())
    confidence = sum(b[2] for b in boxes) / len(boxes) if boxes else 0.0
    return text, float(confidence), time.perf_counter() - start


# ---------------------------------------------------------------------------------------
# Handwritten English: Gemma 3 4B vision (D29)
# ---------------------------------------------------------------------------------------
HANDWRITING_MODEL = "mlx-community/gemma-3-4b-it-4bit"  # same files as the summary model (D21)
HANDWRITING_PROMPT = ("Transcribe all the text in this image exactly as written, in its original "
                      "language and script. Keep the line breaks. Output only the text, no comments.")
_vlm = None  # (model, processor), loaded on first use: a few seconds from the repo cache


def get_handwriting_reader():
    """Load Gemma with its vision part via mlx-vlm, from KURAL/.cache only (offline, D7, D24)."""
    global _vlm
    if _vlm is None:
        from mlx_vlm import load  # Apple Silicon only; in the "summary" extra
        _vlm = load(HANDWRITING_MODEL)
    return _vlm


def handwriting_to_text(image_bytes: bytes, max_tokens: int = 400) -> tuple[str, float]:
    """Read a photo of a handwritten (English) petition. Returns (text, seconds).
    The image is passed to the model as a temporary file and deleted right after."""
    import os
    import tempfile
    from mlx_vlm import generate
    from mlx_vlm.prompt_utils import apply_chat_template

    model, processor = get_handwriting_reader()
    start = time.perf_counter()
    fd, path = tempfile.mkstemp(suffix=".png")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(image_bytes)
        prompt = apply_chat_template(processor, model.config, HANDWRITING_PROMPT, num_images=1)
        result = generate(model, processor, prompt, image=[path], max_tokens=max_tokens,
                          temperature=0.0)
    finally:
        os.remove(path)
    text = getattr(result, "text", result)
    return str(text).strip(), time.perf_counter() - start
