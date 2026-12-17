# EVAL: how we measure, and the results
> **What:** metric definitions, test-set rules and the results tables. This is the ONLY place measured numbers come from; the README, deck and one-page summary copy from here.
> **Read when:** building data, models or the eval harness, and before writing any number anywhere.
> **Cap:** 150 lines. Keep only the latest run per row; older runs go to `docs/archive/EVAL-runs.md`.

## Data splits
- **Train/validation:** generator output only (seeded; note the seed here). Validation is used for thresholds (confidence, duplicate similarity).
- **Test:** the 80 hand-written petitions (20 per style: en, ta, hi, tanglish) plus an optional Telugu slice (D10), stored in `data/test_handwritten.jsonl`. Freeze it before training. Never use it for tuning. Run it once per reported setup.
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
| Date | Setup | Commit | Seed | Dept F1 (en / ta / hi / tanglish / all) | Urg F1 | Crit recall | File |
|---|---|---|---|---|---|---|---|
| 17 Dec | tfidf (C tuned by CV) | 10aaf1c | 42 | 0.57 / 0.70 / 0.67 / 0.86 / 0.71 | 0.81 | 0.67 | `results/tfidf_val_*.json` |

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
| tanglish | — | — | 20 |
| te (optional, D10) | — | — | 0 until written |

### Clerk timing test
Protocol: 3 volunteers, 20 petitions each, by hand and then with Kural (swap the order for half the volunteers). Record minutes and routing errors. Result: —

## Error analysis (10 cases; fill after M5)
| # | Petition (short) | Expected | Got | Why it failed | Fix idea |
|---|---|---|---|---|---|
