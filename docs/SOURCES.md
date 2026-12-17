# SOURCES: cited facts, licences, AI tools
> **What:** every outside fact we state (with its URL), every model, dataset and library we use (with its licence), and every AI assistant used. It feeds the required "tools, models, datasets, AI assistants" list.
> **Read when:** writing any factual claim, adding a model or library, and preparing submission.
> **Cap:** 120 lines · Add a row in the same commit that adds the dependency. A licence marked `TODO(verify)` must be checked on its model card before submission.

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
| intfloat/multilingual-e5-base | Main embedder | MIT, TODO(verify) |
| sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | Baseline embedder | Apache-2.0, TODO(verify) |
| ai4bharat IndicTrans2 distilled 200M | Translate-first ablation | MIT, TODO(verify) |
| mlx-community/gemma-3-4b-it-4bit (Google Gemma 3 4B, 4-bit MLX conversion) via `mlx-lm` (D21) | One-line English summaries | ASSUMPTION: Gemma Terms of Use; TODO(verify) on the model card |
| mlx-lm, mlx | Running the summary model on Apple Silicon | TODO(verify) |
| EasyOCR 1.7.2 (`easyocr`, D19) and its Tamil model `tamil.pth` + CRAFT detector `craft_mlt_25k.pth` (downloaded by `scripts/prefetch_models.py` into `.cache/easyocr`) | Offline OCR of PRINTED Tamil + English petitions | Library: Apache-2.0, read from the installed package's METADATA. Model files: TODO(verify) (the EasyOCR repo is Apache-2.0; the model files' own terms were not checked) |
| Pillow (renders test images), opencv-python-headless, scikit-image and other EasyOCR dependencies | OCR support | TODO(verify) |
| macOS system fonts Arial and Tamil Sangam MN (used only to render OCR test images; fonts are not shipped in the repo) | `scripts/render_petitions.py` | Apple system fonts; the rendered PNGs are generated test images, not distributed fonts |
| scikit-learn, FAISS, FastAPI, Streamlit | Core libraries | BSD-3, MIT, MIT, Apache-2.0, TODO(verify) |

## Datasets
| Dataset | Origin | Licence |
|---|---|---|
| Synthetic petitions (`data/generated/`) | Our seeded generator | Ours (MIT, repo licence) |
| Hand-written test set (`data/test_handwritten.jsonl`) | Written by Team STARK | Ours |

## AI assistants used
| Tool | Used for |
|---|---|
| Claude Code (Opus 5.5 planner; Sonnet and Haiku builders) | Problem choice, deck, doc system, code scaffolding, first drafts of templates. The team reviewed all of it. |
