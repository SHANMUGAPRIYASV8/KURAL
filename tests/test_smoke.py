from pathlib import Path
import kural.config  # noqa: F401  sets HF_HOME before any model import
import pytest

from kural.clean import detect_language, mask_pii
from kural.import_test_csv import convert
from kural.schema import Petition, load_jsonl, save_jsonl


def test_phone_masked():
    assert mask_pii("call 9876543210 now") == "call [PHONE] now"
    assert mask_pii("call 98765 43210 now") == "call [PHONE] now"


def test_phone_with_prefix_masked():
    assert mask_pii("call +91 98765-43210") == "call [PHONE]"
    assert mask_pii("call 09876543210") == "call [PHONE]"


def test_aadhaar_masked():
    assert mask_pii("id 2345 6789 0123") == "id [AADHAAR]"
    assert mask_pii("id 234567890123") == "id [AADHAAR]"


def test_pincode_not_masked():
    assert mask_pii("Puducherry 605001") == "Puducherry 605001"


def test_detect_language():
    assert detect_language("There is no water in our street") == "en"
    assert detect_language("எங்கள் தெருவில் தண்ணீர் இல்லை") == "ta"
    assert detect_language("हमारी गली में पानी नहीं आ रहा है") == "hi"
    assert detect_language("మా వీధిలో నీరు రావడం లేదు") == "te"
    assert detect_language("Theru la thanni varala, romba kashtam") == "tanglish"


def _p(**kw):
    base = dict(id="t1", text="x", language="en", department="roads", urgency="Normal",
                ward="W01", dup_of=None, source="generated")
    base.update(kw)
    return Petition(**base)


def test_schema_round_trip(tmp_path):
    recs = [_p(), _p(id="t2", text="தண்ணீர் இல்லை", language="ta", dup_of="t1")]
    path = tmp_path / "a.jsonl"
    save_jsonl(recs, path)
    assert load_jsonl(path) == recs


def test_schema_rejects_bad_label(tmp_path):
    with pytest.raises(ValueError, match="department"):
        save_jsonl([_p(department="parks")], tmp_path / "b.jsonl")


def test_import_csv_skips_examples(tmp_path):
    from kural.config import DATA_DIR
    n = convert(DATA_DIR / "test_template.csv", tmp_path / "o.jsonl")
    assert n == 0


@pytest.mark.slow
def test_e5_cross_language_similarity():
    from sentence_transformers import SentenceTransformer
    from kural.config import E5_MODEL

    model = SentenceTransformer(E5_MODEL)
    # e5 was trained with a "query: " prefix on every input; without it quality drops.
    texts = [
        "query: There is no water supply in our street",
        "query: எங்கள் தெருவில் தண்ணீர் வரவில்லை",
        "query: There is a big pothole on the main road",
    ]
    e = model.encode(texts, normalize_embeddings=True)  # unit vectors: dot = cosine
    same = float(e[0] @ e[1])
    diff = float(e[0] @ e[2])
    print(f"e5 similarity: en-ta water={same:.3f}, en water vs pothole={diff:.3f}")
    assert same > diff


def test_tanglish_detected_beyond_tiny_list():
    # Regression: this sentence was detected as "en" with the first 13-word list.
    assert detect_language("Respected sir, current kambi arunthu road la kedakku near the school") == "tanglish"


def test_english_with_kinship_word_stays_english():
    assert detect_language("My amma is sick and the water is not coming for 3 days") == "en"


def test_prefilled_sheet_rows_without_text_are_skipped(tmp_path):
    # The prefilled sheet has 80 rows with labels but empty text until writers fill them.
    n = convert(Path(__file__).resolve().parent.parent / "data/test_sheet_prefilled.csv", tmp_path / "o.jsonl")
    assert n == 0
