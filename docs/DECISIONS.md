# DECISIONS: one line each, with its reason
> **What:** every decision that shapes the project, so no session re-argues it. Format: `D# · date · decision · because … · (by whom)`.
> **Read when:** before deciding anything (check it isn't already decided), and right after a decision (append it).
> **Cap:** 120 lines. When full, move superseded lines to `docs/archive/DECISIONS-old.md`.

- D1 · 17 Dec · Problem 1.3 Petition Triage · it scored best on the judging weights; Tamil-speaking team; low build risk · (user + Claude)
- D2 · 17 Dec · Name "Kural" (Tamil for "voice") · it is in the submitted deck · (user)
- D3 · 17 Dec · Embeddings + logistic regression, not a fine-tuned transformer · trains in seconds on a laptop, works across languages, easy for every member to explain · (deck)
- D4 · 17 Dec · Urgency rules can only raise urgency · a missed emergency costs more than a false alarm · (deck)
- D5 · 17 Dec · All models run locally; no outside API for petition text · privacy (DPDP Act 2023), and the demo must not depend on Wi-Fi · (deck)
- D6 · 17 Dec · The test set is hand-written by a teammate and never used in training · template text in both train and test would inflate scores · (deck)
- D7 · 17 Dec · Model caches stay in `KURAL/.cache/` · the owner's rule: no writes outside the project without asking · (user's rules)
- D8 · 17 Dec · Humans push to GitHub; Claude only commits locally · the owner's rule · (user's rules)
- D9 · 17 Dec · One planner session (Opus) delegates to builders and picks model and effort per task · keeps context small and cost matched to the work · (user)
- D10 · 17 Dec · Core languages are EN, TA, HI and Tanglish (20 hand-written test petitions each). Telugu is optional: it is claimed only if teammates write at least 10 Telugu test petitions and spot-check 20 generated Telugu ones; otherwise the final deck drops Telugu · we cannot claim a language nobody on the team has written or checked · (user)
- D11 · 17 Dec · Deadlines: checkpoint 17 Dec 18:00 IST (GitHub link, work done so far); final 18 Dec 12:00 IST (final PPT, demo video, GitHub link) · stated by the organisers via the user · (user)
- D12 · 17 Dec · The live demo runs on the repo owner's MacBook Air M5, 16 GB RAM; we build on a MacBook Pro M3 Pro, 18 GB. Latency is reported from the Air · the judges see the Air, so its numbers are the honest ones · (user)
- D13 · 17 Dec · Summaries use `mlx-lm` inside the project venv with a small 4-bit instruct model (weights in `.cache/huggingface`), picked by measured quality and speed; fallback: first sentence for en, a template line built from our own outputs for other languages · needs no install outside the repo, runs on both Apple-Silicon Macs, and first-sentence alone gives no English summary for ta/hi/tanglish. Ollama is not installed; oMLX exists only on the build Mac, not the demo Mac · (planner)
- D14 · 17 Dec · Git remote is the repo owner's `SHANMUGAPRIYASV8/KURAL`; the humans push, Claude commits locally only · (user)
- D15 · 17 Dec · The planner makes the technical choices itself and keeps building past the 18:00 checkpoint · the user asked it to decide and build, since plans slip · (user)
- D16 · 17 Dec · Urgency rules as in `docs/URGENCY.md` (U1–U21, modifiers M1 duration ≥2 days for water/electricity/sanitation only, M2 vulnerable person raises Normal→High only, never Critical) · keeps every Critical traceable to a named danger, and the 2-day line separates 'getting worse' from 'old' · (planner)
- D17 · 17 Dec · Test rows record `how_written` (human / ai_edited / ai → source handwritten / ai_edited / ai_drafted); accuracy is reported on all rows and on human rows alone; the deck's "hand-written" claim applies only to human rows · the team may use AI, and judges score honesty · (planner, after the user clarified hand-written means typed)
- D18 · 17 Dec · No real petitions, even retyped · real citizen data is banned by the event rules (BRIEF); writers base petitions on real kinds of problems, in their own words · (planner)
- D19 · 17 Dec · The one stretch goal is photo/scan input via offline OCR (EasyOCR inside the venv, Tamil + English, PRINTED text only), started only after the M4 end-to-end demo works, time-boxed to 2 h; it replaces the ward map / voice options · real petitions arrive on paper, so it fits the problem; handwriting OCR is too unreliable to claim · (user asked; planner set the limits)
- D20 · 17 Dec · Duplicate search = e5 vectors with each language's mean vector subtracted ("language centering"), searched within the same ward (and same predicted department), threshold tuned by 5-fold CV · raw e5 similarity is dominated by language: cross-language true pairs (median 0.88) score below same-language non-duplicates; after centering, true cross pairs median 0.43 vs same-ward non-duplicates p95 0.19, and the partner is top-1 for 13/15 cross pairs (planner check on generated data, dev only) · (planner)
