"""Render generated petitions to PNG images (plain black text on white, A5 width) for the OCR benchmark.

    uv run python scripts/render_petitions.py

5 petitions per style (en, ta, hi, tanglish), taken in file order from data/generated/petitions.jsonl.
Output: data/ocr_samples/rendered/<petition id>.png and a fonts.json recording which font was used.
These images are an EASY BEST CASE (perfect digital text, no blur or skew). Real scans and phone
photos will score worse; the team measures those separately with scripts/ocr_bench.py.
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "data" / "ocr_samples" / "rendered"
FONTS = {  # language -> (font file, index inside the .ttc). All are macOS system fonts.
    "en": ("/System/Library/Fonts/Supplemental/Arial.ttf", 0),
    "tanglish": ("/System/Library/Fonts/Supplemental/Arial.ttf", 0),  # Tanglish is Latin letters
    "ta": ("/System/Library/Fonts/Supplemental/Tamil Sangam MN.ttc", 0),
    "hi": ("/System/Library/Fonts/Supplemental/Devanagari Sangam MN.ttc", 0),
}
PER_STYLE = 5
WIDTH = 874  # A5 is 148 mm wide; 148 mm at 150 dpi = 874 px
MARGIN, FONT_SIZE, LINE_GAP = 50, 30, 14


def wrap(text: str, font, draw, max_width: int) -> list[str]:
    """Greedy word wrap: add words to a line until the next word would overflow."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + [line] if line else lines


def render(text: str, language: str, path: Path) -> None:
    font_file, index = FONTS[language]
    font = ImageFont.truetype(font_file, FONT_SIZE, index=index)
    draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines = wrap(text, font, draw, WIDTH - 2 * MARGIN)
    height = 2 * MARGIN + len(lines) * (FONT_SIZE + LINE_GAP)
    image = Image.new("RGB", (WIDTH, height), "white")
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(lines):
        draw.text((MARGIN, MARGIN + i * (FONT_SIZE + LINE_GAP)), line, font=font, fill="black")
    image.save(path)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in open(REPO / "data" / "generated" / "petitions.jsonl", encoding="utf-8")]
    count = {}
    for row in rows:
        lang = row["language"]
        if lang in FONTS and count.get(lang, 0) < PER_STYLE:
            count[lang] = count.get(lang, 0) + 1
            render(row["text"], lang, OUT / f"{row['id']}.png")
    (OUT / "fonts.json").write_text(json.dumps({k: v[0] for k, v in FONTS.items()}, indent=2))
    print("rendered", count, "->", OUT)


if __name__ == "__main__":
    main()
