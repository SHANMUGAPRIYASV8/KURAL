"""Classifier setups for the ablation table. Every setup has the same two methods,
so eval.py can run any of them: add a new class and register it in SETUPS."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegressionCV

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

def _tuned_lr(labels):
    """Logistic regression that picks C by cross-validation on the training labels.
    Uses 5 folds, or fewer when the rarest class has fewer than 5 examples (tiny test fixtures)."""
    from collections import Counter
    folds = max(2, min(5, min(Counter(labels).values())))
    return LogisticRegressionCV(
        Cs=[0.1, 1, 10, 100], cv=folds, scoring="f1_macro", max_iter=3000, class_weight="balanced"
    )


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
        # (planner check, 17 Dec: CV macro-F1 0.65 at C=1 vs 0.77 at C=100), and an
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
