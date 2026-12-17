# EVAL: how we measure, and the results
> **What:** metric definitions, test-set rules and the results tables. This is the ONLY place measured numbers come from; the README, deck and one-page summary copy from here.
> **Read when:** building data, models or the eval harness, and before writing any number anywhere.
> **Cap:** 150 lines. Keep only the latest run per row; older runs go to `docs/archive/EVAL-runs.md`.

## Data splits
- **Train/validation:** generator output only (seeded; note the seed here). Validation is used for thresholds (confidence, duplicate similarity).
- **Test:** the 80 hand-written petitions (20 per style: en, ta, hi, ta_mixed; D22 replaced tanglish with ta_mixed) plus an optional Telugu slice (D10), stored in `data/test_handwritten.jsonl`. Freeze it before training. Never use it for tuning. Run it once per reported setup.
- Planted duplicates: 40 pairs (15 cross-language) in the generator set, plus any pairs the test writers add on purpose (record how many).

## Metrics
| Metric | Definition | Why |
|---|---|---|
| Dept macro-F1 | F1 averaged over the 7 departments, per language style and overall | Judges ask for accuracy on our own held-out set |
| Critical recall | Share of true Critical petitions labelled Critical | A missed emergency is the costliest error |
| Urgency macro-F1 | Over Critical, High, Normal | Overall urgency quality |
| Duplicate P / R / F1 | Over planted pairs, at the tuned similarity threshold | Checks the repeat-complaint claim |
| Needs-human rate | Share sent to a human, plus accuracy on the rest | Shows the abstention trade-off honestly |
| Latency | Median and 95th-percentile ms per petition on the demo laptop | The "< 1 s" target |

## Development runs (validation on GENERATED data; never quote these in the deck)
Template data is easier than real petitions, and val n is small (84 petitions, 15 Critical), so these only compare setups during building.
Macro-F1 averages over labels present in that slice (sklearn default, zero_division=0).
Classification: val split (316 train / 84 val, seed 42). Duplicates: 5-fold by incident over all 400 generated petitions, 40 planted pairs (15 cross-language), threshold tuned on 4 folds; mode chosen per setup (D20).
| Date | Setup | Commit | Dept F1 en / ta / hi / tanglish / all | Urg F1 | Crit recall | Dup mode · thr | Dup F1 | Latency median ms (M3 Pro, no summary) |
|---|---|---|---|---|---|---|---|---|
| 17 Dec | tfidf | 382cf35 | 0.75 / 0.59 / 0.70 / 0.59 / 0.69 | 0.73 | 0.50 | same ward + centred · 0.48 | 0.63 | 0.4 |
| 17 Dec | minilm | 382cf35 | 0.85 / 0.27 / 0.80 / 0.44 / 0.62 | 0.73 | 0.63 | + dept · 0.55 | 0.52 | 7.2 |
| 17 Dec | e5 | 382cf35 | 0.85 / 0.81 / 0.84 / 0.54 / 0.78 | 0.74 | 0.56 | + dept · 0.41 | 0.80 | 10.7 |
| 17 Dec | e5 + rules | 382cf35 | same as e5 | 0.84 | 1.00 | + dept · 0.41 | 0.80 | 11.5 |
| 17 Dec | translate-first (Gemma 3 4B translator; IndicTrans2 is gated) | see `results/translate_val_*.json` | 0.85 / 1.00 / 0.92 / 0.65 / 0.83 | 0.69 | 0.38 | + dept · 0.42 | 0.84 | 900 |

e5 duplicate modes (pooled over 5 folds): all wards raw F1 0.38 (cross recall 0.00) · same ward raw 0.56 (0.00) · same ward + centred 0.76 (0.47) · + predicted dept 0.80 (0.53, near-miss false matches 8/20). Language centring is what makes cross-language matches possible (D20).
Summary model (D21, M3 Pro, 40 dev petitions): gemma-3-4b-it-4bit median 0.63 s, p95 0.75 s (`results/summary_bench_gemma-3-4b-it-4bit_*.json`, re-run 17 Dec); Qwen2.5-1.5B 0.35 / 0.51 s (its file was deleted by mistake).
End-to-end `Kural.process()` latency (M3 Pro, 40 dev petitions, warm): summary on median 638 ms, p95 760 ms; summary off 12.9 / 16.5 ms (`results/latency_e2e_*.json`). The demo Air M5 is not measured yet (T9).
needs_human (D23, val n=84): 22.6% sent to a clerk; accuracy on the rest 0.89; 11/18 wrong routings caught (`results/needs_human_*.json`).
OCR (D19, rendered images = easy best case, 5 per style; `results/ocr_bench_*.json`): median character error rate en 0.02, tanglish 0.02, ta 0.30, hi 0.93 (Hindi not supported by the Tamil+English reader); department kept after OCR en 5/5, tanglish 5/5, ta 3/5; ~1.2–1.6 s per image on the M3 Pro. Real scans and phone photos: not measured yet.
Two-problem detection (D25): 8/15 generated two-problem petitions flagged, 0/385 single-problem falsely flagged (classifier trained on train split; train-side texts in-sample); val share sent to a clerk 25.0%; +11 ms per petition.

## Results (fill only from `eval` runs; record date, commit and seed)
### Ablation (deck slide 8)
| Setup | Dept F1 | Critical recall | Dup F1 | Run |
|---|---|---|---|---|
| TF-IDF + LR (baseline) | — | — | — | — |
| MiniLM + LR | — | — | — | — |
| e5 + LR | — | — | — | — |
| e5 + LR + urgency rules | — | — | — | — |
| Translate-first (IndicTrans2) | — | — | — | — |

### Per language (best setup)
| Style | Dept F1 | Critical recall | n |
|---|---|---|---|
| en | — | — | 20 |
| ta | — | — | 20 |
| hi | — | — | 20 |
| ta_mixed (Tamil + English words) | — | — | 20 |
| tanglish (not human-tested, D22) | dev only | — | 0 |
| te (optional, D10) | — | — | 0 until written |

### Clerk timing test
Protocol: 3 volunteers, 20 petitions each, by hand and then with Kural (swap the order for half the volunteers). Record minutes and routing errors. Result: —

## Error analysis (10 cases; fill after M5)
| # | Petition (short) | Expected | Got | Why it failed | Fix idea |
|---|---|---|---|---|---|
