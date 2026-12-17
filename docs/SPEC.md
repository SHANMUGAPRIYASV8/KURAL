# SPEC: what we are building
> **What:** the agreed scope of Kural: components, input/output contract, label sets, and MVP vs stretch. Items marked OPEN still need a decision; log each one in `docs/DECISIONS.md` once settled.
> **Read when:** before building or changing any component, and when unsure whether something is in scope.
> **Cap:** 180 lines · **Changes:** only after the planner and the user agree; record each in `docs/DECISIONS.md`.

## Promised in the submitted deck (`../Kural_HackNorth_1.3.pdf`)
These are commitments the judges have seen. Each one must exist at the end, or be shown honestly as not done.
1. 7 departments: water supply, roads, electricity, sanitation, health, police, revenue.
2. Urgency in 3 levels: **Critical / High / Normal**, each with a one-line reason. Rules can only **raise** urgency, never lower it.
3. One-line English summary of each petition.
4. Duplicate links across languages (for example a Tamil petition matching an English one).
5. A "needs human" result when confidence is low, or when one petition holds 2 problems (show the top-2 departments).
6. Masking of phone and Aadhaar-like numbers before anything is stored.
7. Fully offline and local: no petition text goes to an outside API.
8. Seeded generator: about 400 synthetic petitions, 4 core language styles (EN, TA, HI, Tanglish) plus Telugu if D10's condition is met, 40 planted duplicate pairs (15 of them cross-language).
9. 80 hand-written test petitions, written by a teammate and never used in training.
10. An ablation table: TF-IDF+LR, MiniLM+LR, e5+LR, e5+LR+urgency rules, and translate-first (IndicTrans2). Columns: Dept F1, Critical recall, Duplicate F1.
11. A per-language report, a confusion matrix and 10 analysed failure cases.
12. A clerk timing test: 3 volunteers route 20 petitions by hand, then with Kural.
13. FastAPI service plus a Streamlit clerk dashboard: a queue sorted by urgency, with confirm and override.
14. A log of every override.
15. Speed TARGET under 1 s per petition on a laptop, summary included. Accuracy TARGET macro-F1 ≥ 0.85 for English and ≥ 0.75 for Tamil.

## Pipeline (one petition)
`input text` → **clean** (Unicode normalise, mask phone/Aadhaar, detect language/script) → **embed** (multilingual-e5-base) → **classify** (logistic regression: department plus urgency; urgency rules can only raise the level) → **duplicates** (cosine search over past petitions, same ward first) → **summary** (local LLM, or first-sentence fallback) → **output JSON** → clerk dashboard.

## Output contract (JSON for each petition)
```
{ "id", "language", "department", "dept_confidence", "dept_top2": [..],
  "urgency": "Critical|High|Normal", "urgency_reason", "summary",
  "duplicates": [{"id","language","similarity","text_snippet"}],
  "needs_human": bool, "needs_human_reason", "masked_text", "latency_ms" }
```

## Labels
- **Departments (7):** water_supply, roads, electricity, sanitation, health, police, revenue.
- **Urgency:**
  - Critical: danger to life or health right now (for example a live wire, fire, sewage in drinking water, a medical emergency).
  - High: an essential service is out or the problem is getting worse (for example no water for days, a road cave-in).
  - Normal: everything else.
  - Full rule list with examples: `docs/URGENCY.md` (task T2).
- **Language styles:** en, ta (Tamil script), hi, tanglish (Tamil in Latin letters), and for the test set ta_mixed (Tamil script with English words mixed in, D22). te (Telugu) only if D10's condition is met.

## Data schema (one JSON object per line, generated and hand-written alike)
`{"id": "gen-0001", "text": "...", "language": "en|ta|hi|ta_mixed|tanglish|te", "department": "<one of 7>", "urgency": "Critical|High|Normal", "ward": "W01".."W20", "dup_of": null or "<id>", "source": "generated|handwritten"}`
Files: `data/generated/petitions.jsonl` (generator, seeded), `data/test_handwritten.jsonl` (humans, via `data/test_template.csv`).

## MVP order (build in this order; each step must run before the next starts)
1. Data generator plus schema, and humans start writing the test set in parallel.
2. Baseline TF-IDF+LR plus an eval harness that prints per-language F1.
3. Embedding classifier, urgency engine and duplicate finder.
4. FastAPI service and the Streamlit dashboard, giving an end-to-end demo.
5. Ablations, error analysis and the clerk timing test.
6. Submission package: README, architecture diagram, one-page summary, final deck and backup video.

## Stretch (only after MVP step 6 is safe)
Chosen (D19): photo/scan input via offline OCR, Tamil + English, printed text only, after MVP step 4, 2-hour cap. Not doing: ward map, voice input, status updates.

## OPEN questions (the user or planner must settle these before building)
- SETTLED-1 (D11): checkpoint 17 Dec 18:00 IST, final 18 Dec 12:00 IST.
- SETTLED-2 (D13): summaries via `mlx-lm` in the venv with a small model; template fallback.
- SETTLED-3 (D10, D22): teammates write the 80 core test petitions (EN, TA, HI, TA-mixed, 20 each), plus Telugu if they can.
- SETTLED-4 (D12): demo on a MacBook Air M5, 16 GB RAM.
