"""Classifier setups for the ablation table. Every setup has the same methods,
so eval.py can run any of them: add a new class and register it in SETUPS."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegressionCV

from kural.clean import mask_pii
from kural.config import DEPARTMENTS, E5_MODEL, MINILM_MODEL, URGENCY
from kural.embed import encode


class Setup:
    """Common interface. name is the key used on the command line and in results files."""

    name: str = "base"
    # False makes embedding setups skip the disk cache (the latency test needs real timings).
    use_cache: bool = True

    def fit(self, texts: list[str], depts: list[str], urgencies: list[str]) -> None:
        raise NotImplementedError

    def predict(self, texts: list[str]) -> list[dict]:
        """One dict per text: department, dept_proba, urgency, urgency_proba."""
        raise NotImplementedError

    def embed(self, texts: list[str]) -> np.ndarray:
        """One L2-normalised row per text, for the duplicate finder. Call after fit()."""
        raise NotImplementedError


def _proba_dict(model, row, all_labels: list[str]) -> dict:
    """Map a probability row to {label: prob}. Labels the model never saw in training get 0."""
    probs = {label: 0.0 for label in all_labels}
    for label, p in zip(model.classes_, row):
        probs[label] = float(p)
    return probs

def _tuned_lr(labels):
    """Logistic regression that picks C by cross-validation on the training labels.
    Uses 5 folds, or fewer when the rarest class has fewer than 5 examples (tiny test fixtures)."""
    from collections import Counter
    folds = max(2, min(5, min(Counter(labels).values())))
    return LogisticRegressionCV(
        Cs=[0.1, 1, 10, 100], cv=folds, scoring="f1_macro", max_iter=3000, class_weight="balanced"
    )


def _predict_from_features(dept_model, urgency_model, X) -> list[dict]:
    """Turn feature rows into the prediction dicts every setup returns."""
    dept_p = dept_model.predict_proba(X)
    urg_p = urgency_model.predict_proba(X)
    out = []
    for d_row, u_row in zip(dept_p, urg_p):
        d = _proba_dict(dept_model, d_row, DEPARTMENTS)
        u = _proba_dict(urgency_model, u_row, URGENCY)
        out.append({
            "department": max(d, key=d.get),
            "dept_proba": d,
            "urgency": max(u, key=u.get),
            "urgency_proba": u,
        })
    return out


class TfidfLR(Setup):
    """Baseline: TF-IDF character n-grams + logistic regression (one model per task)."""

    name = "tfidf"

    def __init__(self):
        # Character n-grams work for Tamil, Devanagari and Latin script alike, with no
        # tokenizer or language-specific word list. char_wb pads n-grams at word edges.
        self.vectorizer = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True
        )
        # class_weight="balanced" so rare classes (Critical) are not ignored.
        # LogisticRegressionCV picks the regularisation strength C by 5-fold cross-validation
        # on the TRAINING data only. With the default C=1 the baseline underfit badly
        # (our check, 17 Dec: CV macro-F1 0.65 at C=1 vs 0.77 at C=100), and an
        # untuned baseline would make our other setups look better than they are.
        # The models are built in fit(), because the number of folds depends on the data.
        self.dept_model = None
        self.urgency_model = None

    def fit(self, texts, depts, urgencies) -> None:
        # Mask phone/Aadhaar numbers first, so the model never sees them (SPEC promise 6).
        X = self.vectorizer.fit_transform([mask_pii(t) for t in texts])
        self.dept_model = _tuned_lr(depts).fit(X, depts)
        self.urgency_model = _tuned_lr(urgencies).fit(X, urgencies)

    def predict(self, texts) -> list[dict]:
        X = self.vectorizer.transform([mask_pii(t) for t in texts])
        return _predict_from_features(self.dept_model, self.urgency_model, X)

    def embed(self, texts) -> np.ndarray:
        """TF-IDF vectors as dense unit-length rows. TF-IDF is not multilingual: a Tamil and
        an English petition share almost no character n-grams, so cross-language similarity
        will be near zero. That is what the duplicate ablation should show."""
        X = self.vectorizer.transform([mask_pii(t) for t in texts]).toarray().astype(np.float32)
        norms = np.linalg.norm(X, axis=1, keepdims=True)
        return X / np.maximum(norms, 1e-12)  # an all-zero row stays zero


class EmbeddingLR(Setup):
    """Sentence embedding (frozen model) + the same CV-tuned logistic regression as TfidfLR."""

    model_name: str = ""

    def __init__(self):
        self.dept_model = None
        self.urgency_model = None

    def embed(self, texts) -> np.ndarray:
        # embed.encode masks PII, adds the e5 prefix when needed, and caches on disk.
        return encode(texts, self.model_name, use_cache=self.use_cache)

    def fit(self, texts, depts, urgencies) -> None:
        X = self.embed(texts)
        self.dept_model = _tuned_lr(depts).fit(X, depts)
        self.urgency_model = _tuned_lr(urgencies).fit(X, urgencies)

    def predict(self, texts) -> list[dict]:
        return _predict_from_features(self.dept_model, self.urgency_model, self.embed(texts))


class MiniLMLR(EmbeddingLR):
    """paraphrase-multilingual-MiniLM-L12-v2 embeddings + logistic regression."""
    name = "minilm"
    model_name = MINILM_MODEL


class E5LR(EmbeddingLR):
    """multilingual-e5-base embeddings + logistic regression."""
    name = "e5"
    model_name = E5_MODEL


class E5Rules(E5LR):
    """Ablation row "e5 + LR + urgency rules": the e5 classifier, then the urgency rule engine
    (kural.urgency.apply_rules) on every prediction. Rules only raise the level (D4)."""
    name = "e5_rules"

    def predict(self, texts) -> list[dict]:
        return self.predict_with_vectors(texts, self.embed(texts))

    def predict_with_vectors(self, texts, vectors) -> list[dict]:
        """Same as predict, but reuses vectors the caller already computed (saves a second
        embedding pass in the live pipeline)."""
        from kural.urgency import apply_rules  # imported here: urgency loads its rule tables
        preds = _predict_from_features(self.dept_model, self.urgency_model, vectors)
        for text, pred in zip(texts, preds):
            result = apply_rules(text, pred["department"], pred["urgency"])
            pred["model_urgency"] = pred["urgency"]  # what the classifier alone said
            pred["urgency"] = result["level"]  # final level: never lower than the model's
            pred["urgency_reason"] = result["reason"]
        return preds


class TranslateE5(E5LR):
    """Ablation row "Translate-first (Gemma 3 4B as translator)": translate non-English petitions
    to English, then the same e5 + LR path on the translated text."""
    name = "translate"

    def embed(self, texts) -> np.ndarray:
        # The language comes from the script of the original text (as the live pipeline does).
        # Duplicate finder: the caller centers these vectors with the ORIGINAL language label.
        # The vectors are now mostly English, so centering should matter less.
        from kural.clean import detect_language
        from kural.translate import to_english
        langs = [detect_language(mask_pii(t)) for t in texts]
        english = to_english(texts, langs, use_cache=self.use_cache)
        return super().embed(english)


# D28: translate when the e5 department confidence is below this (or the needs-human test fires).
# Chosen on the AI-drafted development set (D27): 0.40 -> 7/80 translated, macro-F1 0.88;
# 0.60 -> 27/80, 0.94; 0.80 -> 38/80, 0.95. 0.60 takes most of the gain for a third of the cost.
TRANSLATE_BELOW = 0.60
TRAIN_TRANSLATIONS = "petitions_en.jsonl"  # next to the training file: {"sha256", "english"} rows


def _sha(text: str) -> str:
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def english_training_texts(texts, translations_file=None) -> list[str]:
    """English versions of the training petitions. Read from the committed translations file
    (scripts/translate_training.py writes it), so a fresh laptop does not spend minutes
    translating; a text missing from the file is translated now with Gemma."""
    import json
    from pathlib import Path
    from kural.clean import detect_language
    from kural.config import DATA_DIR
    path = Path(translations_file) if translations_file else DATA_DIR / "generated" / TRAIN_TRANSLATIONS
    known = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                known[row["sha256"]] = row["english"]
    missing = [t for t in texts if _sha(t) not in known]
    if missing:
        from kural.translate import to_english
        langs = [detect_language(mask_pii(t)) for t in missing]
        for t, e in zip(missing, to_english(missing, langs)):
            known[_sha(t)] = e
    return [known[_sha(t)] for t in texts]


class HybridE5(E5Rules):
    """e5 + rules first; translate only when unsure (D28).

    In words: the fast e5 model decides every petition. When it is unsure (the same test that
    sends a petition to a clerk, D23, but with the confidence line raised to TRANSLATE_BELOW:
    top department below 0.60, or the 2nd department at or above top2_threshold), the petition is translated to English with Gemma and a second
    department model, trained on English translations of the training petitions, decides the
    department instead. Urgency stays with e5 + rules (better Critical recall than translate-first
    on the AI-drafted set), re-checked with the new department. Duplicates use the e5 vectors.
    If translation is not available (no Gemma), the e5 answer is kept."""
    name = "hybrid"

    def __init__(self):
        super().__init__()
        self.en_dept_model = None
        self.conf_threshold = None
        self.top2_threshold = None

    def fit(self, texts, depts, urgencies) -> None:
        super().fit(texts, depts, urgencies)
        english = english_training_texts(texts)
        self.en_dept_model = _tuned_lr(depts).fit(encode(english, self.model_name), depts)
        from kural.pipeline import needs_human_thresholds  # read here: avoids an import cycle
        self.conf_threshold, self.top2_threshold = needs_human_thresholds()

    def is_unsure(self, dept_proba: dict) -> bool:
        ranked = sorted(dept_proba.values(), reverse=True)
        second = ranked[1] if len(ranked) > 1 else 0.0
        return (ranked[0] < max(self.conf_threshold, TRANSLATE_BELOW)
                or second >= self.top2_threshold)

    def predict_with_vectors(self, texts, vectors) -> list[dict]:
        from kural.clean import detect_language
        from kural.urgency import apply_rules
        preds = super().predict_with_vectors(texts, vectors)
        unsure = [i for i, p in enumerate(preds) if self.is_unsure(p["dept_proba"])]
        for p in preds:
            p["dept_source"] = "e5"
        if not unsure:
            return preds
        try:
            from kural.translate import to_english
            sub = [texts[i] for i in unsure]
            english = to_english(sub, [detect_language(mask_pii(t)) for t in sub],
                                 use_cache=self.use_cache)
        except Exception:  # no Gemma on this machine: keep the e5 answers
            for i in unsure:
                preds[i]["dept_source"] = "e5 (translation unavailable)"
            return preds
        proba = self.en_dept_model.predict_proba(encode(english, self.model_name, use_cache=self.use_cache))
        for i, eng, row in zip(unsure, english, proba):
            p = preds[i]
            # English text is not translated: it goes to the English-trained model as it is.
            is_en = detect_language(mask_pii(texts[i])) == "en"
            d = _proba_dict(self.en_dept_model, row, DEPARTMENTS)
            p["e5_department"] = p["department"]
            p["department"], p["dept_proba"] = max(d, key=d.get), d
            p["dept_source"] = "english_model" if is_en else "translated"
            p["english_text"] = eng
            result = apply_rules(texts[i], p["department"], p["model_urgency"])
            p["urgency"], p["urgency_reason"] = result["level"], result["reason"]
        return preds


SETUPS = {"tfidf": TfidfLR, "minilm": MiniLMLR, "e5": E5LR, "e5_rules": E5Rules,
          "translate": TranslateE5, "hybrid": HybridE5}
