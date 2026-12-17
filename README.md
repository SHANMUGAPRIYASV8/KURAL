# KURAL
Kural (குரல், "voice") is offline AI triage for citizen petitions. It reads a petition in English, Tamil, Hindi or Tanglish (Tamil typed in English letters), routes it to one of 7 departments, gives an urgency level (Critical / High / Normal) with a one-line reason, writes a one-line English summary, and links repeat complaints, including across languages. Nothing leaves the laptop.

Team STARK · HackNorth Polar Edition 2026 · Problem 1.3 Petition Triage Engine

> **Status (17 Dec, checkpoint):** work in progress. The pipeline, API, clerk dashboard, urgency rules and evaluation harness run. All numbers so far are development numbers on synthetic data, not results; final results on our human-written test set go in `docs/EVAL.md`. Telugu is not claimed yet (see `docs/DECISIONS.md` D10).

## How it works
`petition text` → clean (Unicode normalise, mask phone / Aadhaar numbers, detect language) → embed (multilingual-e5-base) → classify department and urgency (logistic regression) → urgency rules, which can only raise the level and give the reason (`docs/URGENCY.md`) → duplicate search (FAISS cosine over past petitions) → one-line summary → JSON → clerk dashboard (queue sorted by urgency, confirm / override, every override logged).

## Setup
```
uv sync                          # install dependencies (Python 3.11)
uv run pytest -m "not slow"      # fast tests
uv run pytest -m slow -s         # loads multilingual-e5-base; downloads about 1.1 GB (e5; MiniLM adds ~0.4 GB when first loaded) into .cache/ the first time
uv sync --extra summary          # Apple Silicon only: adds mlx-lm for the summary model
```
Model files are cached in `.cache/huggingface` inside the repo (gitignored).

## Run
```
uv run python -m kural.generate --seed 42 --n 400 --out data/generated/petitions.jsonl   # synthetic training data
uv run python -m kural.eval --setup e5 --split val                                         # setups: tfidf, minilm, e5, e5_rules
uv run streamlit run src/kural/dashboard.py                                                # clerk dashboard
uv run uvicorn kural.api:app --host 127.0.0.1 --port 8765                                  # local API: POST /triage, GET /queue, POST /override
```

## Data and honesty
- Training data is synthetic, from a seeded generator (`src/kural/generate.py`). No real citizen data is used anywhere (event rule).
- The test set is written by teammates; each row records whether it was written by a person or drafted with AI (`docs/TEST_PROMPTS.md`, D17), and accuracy is reported for both.
- Models, libraries, datasets and AI assistants used are listed with licences in `docs/SOURCES.md`.
