# KURAL
Kural (குரல், "voice") is offline AI triage for citizen petitions. It reads a petition in English, Tamil, Hindi or Tanglish (Tamil typed in English letters), routes it to one of 7 departments, gives an urgency level (Critical / High / Normal) with a one-line reason, writes a one-line English summary, and links repeat complaints, including across languages. Nothing leaves the laptop.

Team STARK · HackNorth Polar Edition 2026 · Problem 1.3 Petition Triage Engine

> **Status (17 Dec, evening):** the pipeline, API, clerk dashboard, urgency rules, OCR input and evaluation harness run. Results on the team's 80-petition test set (en / ta / hi / Tamil mixed with English) are in `docs/EVAL.md`: department F1 0.90, Critical recall 0.89 with the live setup. Some test rows were written with AI help and AI use was not recorded per row, so we do not call the set hand-written. Telugu is not claimed yet (see `docs/DECISIONS.md` D10).

## How it works
```mermaid
flowchart LR
    A[Petition text<br/>en / ta / hi / mixed] --> B[Clean<br/>mask phone + Aadhaar<br/>detect language]
    B --> C[Embed<br/>multilingual-e5-base]
    C --> D[Classify<br/>logistic regression<br/>department + urgency]
    D -->|unsure| T[Translate to English<br/>Gemma 3 4B on-device<br/>re-decide department]
    T --> E
    D --> E[Urgency rules<br/>can only RAISE<br/>+ one-line reason]
    C --> F[Duplicate search<br/>remove language direction<br/>same ward + department<br/>FAISS cosine]
    B --> G[Summary<br/>Gemma 3 4B on-device<br/>template fallback]
    E --> H[JSON result]
    F --> H
    G --> H
    H --> I[Clerk dashboard<br/>queue by urgency<br/>confirm / override<br/>override log]
```
Everything runs on the laptop: no petition text leaves it (D5). Masking happens first, so nothing unmasked is stored or embedded.
- **Department and urgency:** e5 sentence embeddings + logistic regression, trained on synthetic petitions in seconds (D3). When that model is unsure (top department below 0.60, about a third of free-written petitions), the petition is translated to English on-device and a second model trained on English translations decides the department (D28). This kept most of the accuracy of translating everything at a fraction of the time (`docs/EVAL.md`).
- **Urgency rules** (`docs/URGENCY.md`): 21 keyword rules in 4 languages that can only raise the model's level, never lower it, because a missed emergency costs more than a false alarm (D4). Each gives the reason shown to the clerk.
- **Duplicates:** e5 vectors carry a strong "which language is this" signal, so a Tamil and an English description of the same problem look less alike than two unrelated English ones. We subtract each language's average vector, then search the same ward and department (D20).
- **Needs human:** low department confidence, or two likely departments (a petition with two problems), sends the petition to a clerk with the top-2 shown.

## Setup
```
uv sync                          # install dependencies (Python 3.11)
uv run pytest -m "not slow"      # fast tests
uv run pytest -m slow -s         # loads multilingual-e5-base; downloads about 1.1 GB (e5; MiniLM adds ~0.4 GB when first loaded) into .cache/ the first time
uv sync --extra summary          # Apple Silicon only: adds mlx-lm for the summary model
```
Model files are cached in `.cache/huggingface` (and `.cache/easyocr` for the OCR models) inside the repo (gitignored).

## Run
```
uv run python -m kural.generate --seed 42 --n 400 --out data/generated/petitions.jsonl   # synthetic training data
uv run python -m kural.eval --setup e5 --split val                                         # setups: tfidf, minilm, e5, e5_rules, translate (Gemma), hybrid (the live one)
uv run streamlit run src/kural/dashboard.py                                                # clerk dashboard
uv run uvicorn kural.api:app --host 127.0.0.1 --port 8765                                  # local API: POST /triage, GET /queue, POST /override
```

### Photo or scan input (offline, D19, D29)
The dashboard has a photo uploader with two readers. Pick what is in the photo:
- **Printed (Tamil or English):** EasyOCR. **Printed only. No Hindi** (EasyOCR cannot combine Tamil and Hindi in one reader). Tamil is much weaker than English (`results/ocr_bench_*.json`).
- **Handwritten English:** the vision part of the same local Gemma 3 4B used for summaries (`mlx-vlm`, Apple Silicon). About 3–6 s per photo. **Tamil handwriting is not supported.**

The text goes into the editable petition box, so the clerk fixes mistakes before pressing Triage.
```
uv run python scripts/render_petitions.py      # makes data/ocr_samples/rendered/<id>.png from generated petitions
uv run python scripts/ocr_bench.py             # OCR + triage agreement on those images, per style
# measure the team's real scans / phone photos: name each image by test id (EN-04.jpg, TA-02.png) in one folder
uv run python scripts/ocr_bench.py --images data/ocr_samples/scans --texts data/test_sheet_prefilled.csv
```

## Run on a fresh Mac (the demo laptop)
Tested on Apple Silicon. Do this once, while online; afterwards the demo runs with Wi-Fi off.
```
brew install uv                                   # the Python tool we use (skip if installed)
git clone https://github.com/SHANMUGAPRIYASV8/KURAL.git && cd KURAL
uv sync --extra summary                           # Python 3.11 + libraries, inside the project
uv run python scripts/prefetch_models.py          # ~4.7 GB of models into KURAL/.cache/
uv run pytest -m "not slow" -q                    # quick check: everything should pass
```
Then turn Wi-Fi OFF and run `uv run streamlit run src/kural/dashboard.py`. Click "Load 10 sample petitions", triage one petition by hand, and check the latency shown. Faster alternative to the download: copy the `.cache` folder from the build Mac (AirDrop or USB) into the cloned `KURAL` folder.

## Data and honesty
- Training data is synthetic, from a seeded generator (`src/kural/generate.py`). No real citizen data is used anywhere (event rule).
- Test set: 80 petitions written by teammates and never used in training or tuning. Some were written with AI help and this was not recorded per row, so we report them as team-written, not hand-written (D30). Phone and ID numbers are masked.
- A second set of 80 petitions drafted by an outside AI chatbot from our prompts was scored once untouched, then used to fix urgency wording and the duplicate threshold; its later numbers are in-sample and labelled so (D27).
- Models, libraries, datasets and AI assistants used are listed with licences in `docs/SOURCES.md`.
