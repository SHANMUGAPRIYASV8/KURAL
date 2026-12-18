# SOURCES: cited facts, licences, AI tools
> **What:** every outside fact we state (with its URL), every model, dataset and library we use (with its licence), and every AI assistant used. It feeds the required "tools, models, datasets, AI assistants" list.

## Cited facts
| Fact | Source | Checked |
|---|---|---|
| 22,23,186 grievances registered on CPGRAMS in 2024-25 | PIB, Rajya Sabha reply: https://pib.gov.in/PressReleasePage.aspx?PRID=2223804 | Via search summary; TODO(verify): open the page |
| Average disposal time 2024-25: State/UT governments 64 days, central ministries 15 days | Same PIB release | Same: TODO(verify) |
| Tamil Nadu proposed AI to classify, route and de-duplicate grievances (e-Sevai 2.0) | https://www.dtnext.in/news/tamilnadu/tamil-nadu-ai-enabled-e-sevai-20-to-bring-1000-services-under-one-platform | Via search summary; TODO(verify) |
| The Naan Mudhalvan challenge list asks for a petition-triage AI | Official problem statement, slide 8 | Yes |
| 37,000 clerk-hours/yr if 1 min is saved per grievance | Our arithmetic: 22,23,186 min ÷ 60 ≈ 37,053 h (an illustration, not a measurement) | Yes |

## Models and libraries
| Item | Use | Licence |
|---|---|---|
| intfloat/multilingual-e5-base | Main embedder | MIT, read from the cached model card (`license:` field) or the installed package's metadata on 17 Dec |
| sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | Baseline embedder | Apache-2.0, same check |
| ai4bharat IndicTrans2 distilled 200M | Planned for the translate-first ablation; NOT used: the model is gated on Hugging Face (login + terms), so Gemma 3 4B translates instead (T19) | Not downloaded, not used |
| mlx-community/gemma-3-4b-it-4bit (Google Gemma 3 4B, 4-bit MLX conversion) via `mlx-lm` (D21) | One-line English summaries, and the translator in the translate-first ablation | Gemma Terms of Use: the cached model card says `license: gemma` |
| mlx-lm, mlx | Running the summary model on Apple Silicon | MIT, MIT (package metadata) |
| mlx-vlm (with its dependencies mlx-audio, sounddevice, opencv-python) | Running Gemma 3 4B's vision part to read handwritten English photos (D29) | MIT, MIT, MIT, Apache-2.0 (package metadata) |
| mlx-community/Qwen2.5-1.5B-Instruct-4bit | Compared against Gemma for summaries (D21), not shipped in the demo | Apache-2.0 (model card) |
| EasyOCR 1.7.2 (`easyocr`, D19) and its Tamil model `tamil.pth` + CRAFT detector `craft_mlt_25k.pth` (downloaded by `scripts/prefetch_models.py` into `.cache/easyocr`) | Offline OCR of PRINTED Tamil + English petitions | Library: Apache-2.0, read from the installed package's METADATA. Model files: TODO(verify) (the EasyOCR repo is Apache-2.0; the model files' own terms were not checked) |
| Pillow (renders test images), opencv-python-headless, scikit-image, PyTorch (EasyOCR and sentence-transformers run on it) | OCR and embedding support | MIT-CMU, Apache-2.0, BSD, BSD-style (package metadata) |
| macOS system fonts Arial and Tamil Sangam MN (used only to render OCR test images; fonts are not shipped in the repo) | `scripts/render_petitions.py` | Apple system fonts; the rendered PNGs are generated test images, not distributed fonts |
| scikit-learn, FAISS (faiss-cpu), FastAPI, Streamlit, sentence-transformers, uvicorn | Core libraries | BSD-3-Clause, MIT, MIT, Apache-2.0, Apache-2.0, BSD-3-Clause (package metadata) |

## Datasets
| Dataset | Origin | Licence |
|---|---|---|
| Synthetic petitions (`data/generated/`) | Our seeded generator | Ours (MIT, repo licence) |
| Test set (`data/test_handwritten.jsonl`; the file name is historical) | Written by Team STARK; some rows with AI help, not recorded per row, so every row is `team_unknown` and the set is not called hand-written (D30) | Ours |

## AI assistants used
| Tool | Used for |
|---|---|
| Claude Code (Anthropic; Opus, Sonnet and Haiku models) | Problem choice, deck, project docs, code scaffolding, first drafts of templates. The team reviewed all of it. |
| ChatGPT / Gemini (teammates' choice, per `docs/TEST_PROMPTS.md`) | Drafting test petitions; only rows marked `ai` or `ai_edited` |
| Google Translate | Hindi test rows when no Hindi speaker wrote them (D26) |
