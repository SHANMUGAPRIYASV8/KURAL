# EVAL: how we measure, and the results
> **What:** metric definitions, test-set rules and the results tables. This is the ONLY place measured numbers come from; the README, deck and one-page summary copy from here.

## Data splits
- **Train/validation:** generator output only (seeded; note the seed here). Validation is used for thresholds (confidence, duplicate similarity).
- **Test:** the 80 team-written petitions (20 per style: en, ta, hi, ta_mixed; D22 replaced tanglish with ta_mixed), stored in `data/test_handwritten.jsonl` (file name kept from the plan; every row is `team_unknown`, see Results: AI use was not recorded, so no row is claimed as hand-written). Telugu was not written (D10).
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
End-to-end `Kural.process()` latency (M3 Pro, 40 dev petitions, warm): summary on median 638 ms, p95 760 ms; summary off 12.9 / 16.5 ms (`results/latency_e2e_*.json`). The demo Air M5 (live code, 18 Dec): median 484 ms, p95 613 ms with summary; details below.
needs_human (D23, val n=84): 22.6% sent to a clerk; accuracy on the rest 0.89; 11/18 wrong routings caught (`results/needs_human_*.json`).
OCR (D19, rendered images = easy best case, 5 per style; `results/ocr_bench_*.json`): median character error rate en 0.02, tanglish 0.02, ta 0.30, hi 0.93 (Hindi not supported by the Tamil+English reader); department kept after OCR en 5/5, tanglish 5/5, ta 3/5; ~1.2–1.6 s per image on the M3 Pro. Real scans and phone photos: not measured yet.
Two-problem detection (D25): 8/15 generated two-problem petitions flagged, 0/385 single-problem falsely flagged (classifier trained on train split; train-side texts in-sample); val share sent to a clerk 25.0%; +11 ms per petition.

## AI-drafted test set: first run, no tuning (17 Dec 19:45, commit c3c3b60, seed 42)
80 petitions (20 each en / ta / hi / ta_mixed) written by an outside AI chatbot from our four prompts in `docs/TEST_PROMPTS.md`, all `how_written = ai` (`data/test_md/`, imported to `data/test_ai_drafted.jsonl`). Never used in training. Labels are the planned slots (`data/test_sheet_prefilled.csv`); all 80 matched. This is NOT the hand-written set: report it as "AI-drafted by a different model than our training data". Files: `results/*_testdryrun_20261217-1945.json`.

| Setup | Dept F1 en / ta / hi / ta_mixed / all | Urg F1 | Critical recall all (en / ta / hi / ta_mixed) | Dup P / R / F1 | Median ms |
|---|---|---|---|---|---|
| tfidf | 0.75 / 0.50 / 0.57 / 0.72 / 0.68 | 0.61 | 0.47 (0.33 / 0.50 / 0.25 / 0.80) | 1.00 / 0.05 / 0.09 | 0.5 |
| minilm | 0.81 / 0.35 / 0.85 / 0.72 / 0.70 | 0.44 | 0.37 (0.50 / 0.25 / 0.50 / 0.20) | 1.00 / 0.14 / 0.24 | 7.5 |
| e5 | 0.92 / 0.61 / 0.68 / 0.95 / 0.81 | 0.73 | 0.79 (0.83 / 0.50 / 0.75 / 1.00) | 1.00 / 0.23 / 0.37 | 12.0 |
| e5 + rules | 0.92 / 0.61 / 0.68 / 0.95 / 0.81 | 0.72 | 0.79 (0.83 / 0.50 / 0.75 / 1.00) | 1.00 / 0.23 / 0.37 | 12.6 |
| translate-first (Gemma 3 4B) | 1.00 / 0.77 / 0.95 / 1.00 / 0.95 | 0.78 | 0.63 (0.50 / 0.75 / 0.75 / 0.60) | 1.00 / 0.59 / 0.74 | 1003 |

What this shows (error analysis, first look):
- Critical: 19 Critical petitions; e5 + rules rated 15 Critical and the other 4 High; none fell to Normal. All 4 misses belong to rules we already have, but the keywords missed the wording: EN-17 "no cover slab" (U7), HI-08 "बेटी नहीं मिल रही" (U6, missing child), TA-10 colloquial "வீட்டுக்குள்ள இடுப்பளவு தண்ணி" (U9), TA-19 "சாக்கடைக் குழாய் உடைந்து குடிநீரோடு கலக்கிறது" (U3). The rules added no Critical catches on this set (0.79 with and without), against +0.44 on generated data: fixed keyword lists are brittle against free wording.
- Duplicates: precision stays 1.00 but recall falls from 0.53 cross-language on generated data to 0.22. Diagnosis on e5 centred vectors: the 22 true pairs have median similarity 0.35 (min 0.13, max 0.58); 110 same-ward non-duplicates median 0.10, p95 0.27, max 0.36. The threshold 0.41 was tuned on generated data, where duplicates are closer; here most true pairs sit below it. ta_mixed has no centering mean of its own (it never appears in training), so it falls back to the overall mean.
- Translate-first wins department (0.95 vs 0.81; Tamil 0.77 vs 0.61, Hindi 0.95 vs 0.68) and duplicates (0.74 vs 0.37), but loses Critical recall (0.63 vs 0.79) and is ~80x slower (1.0 s vs 12 ms per petition, M3 Pro). On generated data it was level with e5 on department; free-written text is where translation helps.
- Department (e5): Tamil (0.61) and Hindi (0.68) are the weak styles; long, rambling petitions and petitions whose problem shows only through consequences cause most errors.

After the D27 fixes (urgency wording for U3/U6/U7/U9, duplicate threshold 0.30 chosen on this set): IN-SAMPLE, optimistic, not a test result. e5 + rules on the AI-drafted set: Critical recall 0.95 (18/19; HI-08 still missed: words sit between "बेटी" and "नहीं मिल रही", which a keyword list cannot bridge), urgency F1 0.76, duplicates P 0.95 / R 0.82 / F1 0.88; department unchanged 0.81 (`results/e5_rules_testdryrun_20261217-1950.json`). Generated validation unchanged: dept 0.78, urgency 0.84, Critical recall 1.00 (`results/e5_rules_val_20261217-1950.json`). The new phrases push no other petition of the 480 (400 generated + 80 AI-drafted) to Critical.

Hybrid (D28: e5 + rules, translate with Gemma only when e5 is unsure: top department < 0.60 or 2nd ≥ 0.45). The 0.60 line was chosen on the AI-drafted dev set (7/80 translated → F1 0.88, 27/80 → 0.94, 38/80 → 0.95), so those numbers are IN-SAMPLE: dept 0.94 (en 1.00 / ta 0.68 / hi 1.00 / ta_mixed 1.00), urgency F1 0.76, Critical recall 0.95, dup F1 0.88; median 16 ms, p95 1.9 s per petition without summary (`results/hybrid_testdryrun_20261217-2007.json`). Generated validation, which did not choose anything here: dept 0.82 (e5 + rules 0.78, translate-first 0.83), urgency 0.85, Critical recall 1.00, median 14 ms, p95 1.1 s (`results/hybrid_val_20261217-2008.json`).
End-to-end with hybrid + summary (M3 Pro, 40 dev petitions, 17 Dec 20:12): median 1416 ms, p95 1757 ms, summary median 1350 ms (`results/latency_e2e_summary-on_20261217-201224.json`). Measured while LM Studio was running on the same Mac; the summary alone took 638 ms in the 14:43 run, so re-measure on the demo Air before quoting.

**Demo laptop (MacBook Air M5, 16 GB), OLD CODE (c3c3b60, before the hybrid D28 and urgency fixes D27; the Air had not pulled the newer commits), do not quote for the live setup:** end-to-end `Kural.process()` with e5 + rules + Gemma summary, 40 dev petitions (10 each en / ta / hi / tanglish), warm, LM Studio closed, 18 Dec 09:01: **median 495 ms, p95 670 ms, max 975 ms**; summary median 462 ms (93% of the time), p95 554 ms; all 40 summaries came from Gemma (none fell back). All 40 under 1 s on that code. Re-measure on the Air with the live hybrid code before quoting.

**Demo laptop, LIVE code (a59e0d2: hybrid D28 + urgency fixes D27 + Gemma summary; the number to quote):** same 40 dev petitions, warm, 18 Dec 09:22: **median 484 ms, p95 613 ms, max 1686 ms**; summary median 462 ms (95% of the median), p95 554 ms; all 40 summaries from Gemma. The "< 1 s including summary" target holds at the median and p95; 1 of the 40 took longer (gen-0027, 1.7 s; next slowest 0.63 s), most likely a petition the hybrid sent to Gemma for translation (ASSUMPTION: per-petition dept_source was not recorded). File: `results/latency_e2e_summary-on_20261218-092218.json`. File: `results/latency_e2e_summary-on_20261218-090122.json` (made on the Air).

Handwriting reader (D29, Gemma 3 4B vision, M3 Pro): a 5-line English petition rendered in a handwriting-style font (Bradley Hand, not real ink) came back word-perfect in 3.3–5.5 s; load from `.cache` 4.9 s. A printed Tamil image read by the same model came back with most words wrong, so Tamil stays with EasyOCR (printed only). Real handwritten photos: not measured yet.

## Results (fill only from `eval` runs; record date, commit and seed)
Team test set: 80 petitions (20 each en / ta / hi / ta_mixed) written by Team STARK in the shared sheet, labels = the planned slots (none changed), never used in training or for any choice. **`how_written` was not recorded**, and the team says some rows were written with AI help, so every row is `team_unknown` and NO row is claimed as hand-written; the human-only slice is empty. No row copies the AI-drafted set (highest text similarity 0.48). Phone / ID numbers were masked before storing (17 rows). One run per setup, 17 Dec 21:15–21:28, commit 89af3c2, seed 42; everything (D27 urgency wording, duplicate threshold 0.30, D28 0.60 line) was fixed before this run. Files: `results/*_test_20261217-21*.json`. Critical petitions: 19.

### Ablation (deck slide 8)
| Setup | Dept F1 (en / ta / hi / ta_mixed / all) | Urgency F1 | Critical recall | Dup P / R / F1 | Median / p95 ms* |
|---|---|---|---|---|---|
| TF-IDF + LR (baseline) | 0.79 / 0.83 / 0.75 / 0.68 / 0.77 | 0.61 | 0.53 | 1.00 / 0.23 / 0.37 | 1 / 1 |
| MiniLM + LR | 0.74 / 0.37 / 0.83 / 0.60 / 0.66 | 0.44 | 0.21 | 0.44 / 0.18 / 0.26 | 16 / 19 |
| e5 + LR | 0.79 / 0.75 / 1.00 / 0.84 / 0.87 | 0.64 | 0.58 | 1.00 / 0.27 / 0.43 | 23 / 32 |
| e5 + LR + urgency rules | 0.79 / 0.75 / 1.00 / 0.84 / 0.87 | 0.73 | 0.89 | 1.00 / 0.27 / 0.43 | 24 / 38 |
| **Hybrid (live): e5 + rules, translate when unsure (D28)** | 0.85 / 0.82 / 1.00 / 0.89 / **0.90** | 0.73 | **0.89** | 1.00 / 0.27 / 0.43 | 29 / 2819 |
| Translate-first (Gemma 3 4B; IndicTrans2 is gated) | 0.85 / 0.82 / 1.00 / 0.89 / 0.90 | 0.70 | 0.53 | 1.00 / 0.41 / 0.58 | 2464 / 6772 |

*Classification only, no summary, M3 Pro, while other GPU work (LM Studio, other runs) was active on the same Mac: treat as upper bounds. Demo Air, live code, end-to-end with summary: median 484 ms, p95 613 ms, max 1686 ms (see above).

### Per language (hybrid, the live setup)
| Style | Dept F1 | Critical recall | n |
|---|---|---|---|
| en | 0.85 | 1.00 | 20 |
| ta | 0.82 | 1.00 | 20 |
| hi | 1.00 | 0.75 | 20 |
| ta_mixed (Tamil + English words) | 0.89 | 0.80 | 20 |
| tanglish (not human-tested, D22) | dev only | — | 0 |
| te (optional, D10) | — | — | 0 (not written) |

What the team set shows:
- The urgency rules are the biggest single gain: Critical recall 0.58 → 0.89 (11 → 17 of 19). Translate-first catches only 0.53.
- Hybrid = translate-first on department (0.90) while keeping the rules' Critical recall, at a median of tens of ms instead of 2.5 s.
- Duplicates are the weak output: precision 1.00 but recall 0.27. Diagnosis (analysis only, nothing tuned): true pairs median similarity 0.26 (min 0.00), same-ward non-duplicates p95 0.40, max 0.57, so no threshold separates them. Different writers of the same incident named different places, landmarks and added From/To headers. Text similarity alone cannot link such duplicates; matching the area name (future work) would.
- A real cursive handwritten letter (`data/ocr_samples/handwritten/EN-letter-01.jpg`, phone photo, pink ink) read by the D29 reader in 10 s: character error rate 0.054 against our own reading (`EN-letter-01.txt`; word match 0.86; e.g. "I am" → "Jam", "noise" → "more"). One letter, so an example, not a rate; triage gave police (correct) but High, because "SKS school" fired the vulnerable-person modifier (M2). Removing school/hospital from M2 changed little on the dev sets (1 fewer false raise), so M2 stays; over-raising Normal → High is a known weakness (13 Normal rows raised on the AI-drafted set).

### Clerk timing test
Protocol: 3 volunteers, 20 petitions each, by hand and then with Kural (swap the order for half the volunteers). Record minutes and routing errors. Result: —

## Error analysis (10 cases; fill after M5)
| # | Petition (short) | Expected | Got | Why it failed | Fix idea |
|---|---|---|---|---|---|
