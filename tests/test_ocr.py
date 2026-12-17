"""OCR tests (D19). The slow one runs the real EasyOCR models on two rendered images
(made by scripts/render_petitions.py): one English, one Tamil."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from ocr_bench import cer, edit_distance, normalise  # noqa: E402


def test_edit_distance_and_cer():
    assert edit_distance("kitten", "sitting") == 3  # the textbook example
    assert edit_distance("", "abc") == 3
    assert cer("a  b\nc", "a b c") == 0.0  # whitespace is normalised first
    assert cer("abcd", "abxd") == 0.25
    assert normalise(" a \n b ") == "a b"


def _first_rendered(language: str):
    """(id, original text) of the first rendered petition in this language."""
    for line in open(REPO / "data" / "generated" / "petitions.jsonl", encoding="utf-8"):
        row = json.loads(line)
        if row["language"] == language and (REPO / "data/ocr_samples/rendered" / f"{row['id']}.png").exists():
            return row["id"], row["text"]
    pytest.skip("rendered images missing: run scripts/render_petitions.py")


# The OCR runs in a fresh Python process: in the same process as FAISS (other slow tests) it crashed this
# Mac with a segmentation fault, probably two OpenMP libraries clashing. A subprocess is also what proves
# the OCR works on its own, as the dashboard does (it loads the OCR reader first).
RUNNER = """
import json, sys
from kural.ocr import image_to_text
text, confidence, seconds = image_to_text(open(sys.argv[1], "rb").read())
print("RESULT" + json.dumps({"text": text, "confidence": confidence, "seconds": seconds}, ensure_ascii=False))
"""


@pytest.mark.slow
@pytest.mark.parametrize("language,max_cer", [("en", 0.10), ("ta", 0.60)])
def test_ocr_reads_rendered_image(language, max_cer):
    pid, original = _first_rendered(language)
    image = REPO / "data/ocr_samples/rendered" / f"{pid}.png"
    done = subprocess.run([sys.executable, "-c", RUNNER, str(image)], capture_output=True, text=True,
                          cwd=REPO, timeout=300)
    assert done.returncode == 0, done.stderr[-500:]
    out = json.loads(done.stdout.split("RESULT", 1)[1])
    assert out["text"].strip()
    assert 0.0 <= out["confidence"] <= 1.0 and out["seconds"] > 0
    # Thresholds are loose on purpose: Tamil OCR is weak (median CER 0.30 on rendered images).
    assert cer(original, out["text"]) <= max_cer


@pytest.mark.slow
def test_handwriting_reader_reads_handwriting_style_english(tmp_path):
    """D29: Gemma 3 4B vision reads a handwriting-style English image (a font, not real ink:
    real handwriting is measured separately with scripts/ocr_bench-style photos)."""
    from PIL import Image, ImageDraw, ImageFont
    from kural.ocr import handwriting_to_text
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf", 46)
    im = Image.new("RGB", (1200, 200), "white")
    ImageDraw.Draw(im).text((40, 60), "No water in our street for five days.", font=font, fill="navy")
    path = tmp_path / "hw.png"
    im.save(path)
    text, secs = handwriting_to_text(path.read_bytes())
    assert "water" in text.lower() and "five days" in text.lower()
