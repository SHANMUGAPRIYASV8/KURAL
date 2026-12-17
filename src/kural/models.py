"""Classifier setups for the ablation table. Every setup has the same two methods,
so eval.py can run any of them: add a new class and register it in SETUPS."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from kural.clean import mask_pii
from kural.config import DEPARTMENTS, URGENCY


class Setup:
    """Common interface. name is the key used on the command line and in results files."""

    name: str = "base"

    def fit(self, texts: list[str], depts: list[str], urgencies: list[str]) -> None:
        raise NotImplementedError

    def predict(self, texts: list[str]) -> list[dict]:
        """One dict per text: department, dept_proba, urgency, urgency_proba."""
        raise NotImplementedError


def _proba_dict(model, row, all_labels: list[str]) -> dict:
    """Map a probability row to {label: prob}. Labels the model never saw in training get 0."""
    probs = {label: 0.0 for label in all_labels}
    for label, p in zip(model.classes_, row):
        probs[label] = float(p)
    return probs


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
        self.dept_model = LogisticRegression(max_iter=2000, class_weight="balanced")
        self.urgency_model = LogisticRegression(max_iter=2000, class_weight="balanced")

    def fit(self, texts, depts, urgencies) -> None:
        # Mask phone/Aadhaar numbers first, so the model never sees them (SPEC promise 6).
        X = self.vectorizer.fit_transform([mask_pii(t) for t in texts])
        self.dept_model.fit(X, depts)
        self.urgency_model.fit(X, urgencies)

    def predict(self, texts) -> list[dict]:
        X = self.vectorizer.transform([mask_pii(t) for t in texts])
        dept_p = self.dept_model.predict_proba(X)
        urg_p = self.urgency_model.predict_proba(X)
        out = []
        for d_row, u_row in zip(dept_p, urg_p):
            d = _proba_dict(self.dept_model, d_row, DEPARTMENTS)
            u = _proba_dict(self.urgency_model, u_row, URGENCY)
            out.append({
                "department": max(d, key=d.get),
                "dept_proba": d,
                "urgency": max(u, key=u.get),
                "urgency_proba": u,
            })
        return out


# Later: "minilm", "e5", "e5_rules", "translate" are added here, one class each.
SETUPS = {"tfidf": TfidfLR}
