# KURAL
Kural (குரல்) – offline AI triage for citizen petitions. Reads English, Tamil, Hindi, Telugu and Tanglish, routes each petition to the right department, flags urgent cases with a reason, and links repeat complaints across languages. Team STARK · HackNorth Polar Edition 2026 · Problem 1.3

## Setup
```
uv sync                          # install dependencies (Python 3.11)
uv run pytest -m "not slow"      # fast tests
uv run pytest -m slow -s         # loads multilingual-e5-base; downloads about 1.1 GB (e5; MiniLM adds ~0.4 GB when first loaded) into .cache/ the first time
uv sync --extra summary          # Apple Silicon only: adds mlx-lm for the summary model
```
Model files are cached in `.cache/huggingface` inside the repo (gitignored).
