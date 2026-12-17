"""Tests for the urgency rule engine (kural.urgency, docs/URGENCY.md).

The 24 petitions below are the GUIDE examples from URGENCY.md section 8, not the hand-written
test set (D6). Each one must give the expected level and fire exactly the listed rule ids.
"""
import re

import pytest

from kural.config import REPO_ROOT, URGENCY
from kural.rules_data import RULES
from kural.urgency import RANK, apply_rules

# (number, text, department, expected level, expected fired ids)
GUIDE = [
    (1, "A live electric wire has fallen on the road near the school gate on 3rd Cross Street.",
     "electricity", "Critical", ["U1", "M2"]),
    (2, "Drain water is mixing with our drinking water tap; it smells and two children are vomiting.",
     "water_supply", "Critical", ["U3", "M2"]),
    (3, "No drinking water in our street for 4 days; we are buying cans.",
     "water_supply", "High", ["U10", "M1"]),
    (4, "Chain snatching has happened three times this month near the bus stop.",
     "police", "High", ["U19"]),
    (5, "The road in front of our house has small potholes; please resurface it.",
     "roads", "Normal", []),
    (6, "My patta still shows the old owner's name; please update it.",
     "revenue", "Normal", []),
    (7, "எங்கள் தெருவில் மின்கம்பி அறுந்து கீழே கிடக்கிறது, மின்சாரம் பாய்கிறது.",
     "electricity", "Critical", ["U1"]),
    (8, "தெருவில் மூடி இல்லாத மேன்ஹோல் உள்ளது, நேற்று இரவு ஒருவர் விழுந்தார்.",
     "sanitation", "Critical", ["U7"]),
    (9, "மூன்று நாட்களாக எங்கள் பகுதியில் கரண்ட் இல்லை.",
     "electricity", "High", ["U12", "M1"]),
    (10, "சாக்கடை நிரம்பி வழிகிறது, கழிவுநீர் சாலையில் தேங்கி நிற்கிறது.",
     "sanitation", "High", ["U15"]),
    (11, "எங்கள் தெருவில் புதிய குப்பைத் தொட்டி வைக்க வேண்டும்.",
     "sanitation", "Normal", []),
    (12, "பேருந்து நிறுத்தம் அருகே வாகனங்கள் தவறாக நிறுத்தப்படுகின்றன.",
     "police", "Normal", []),
    (13, "हमारी गली में ट्रांसफार्मर से चिंगारी निकल रही है और आग लग गई है।",
     "electricity", "Critical", ["U2"]),
    (14, "मोहल्ले में कई लोगों को उल्टी और दस्त हो रहे हैं।",
     "health", "Critical", ["U5"]),
    (15, "मुख्य सड़क धंस गई है, कल रात एक बाइक गिर गई।",
     "roads", "High", ["U13"]),
    (16, "प्राथमिक स्वास्थ्य केंद्र में दो दिन से डॉक्टर नहीं हैं।",
     "health", "High", ["U18"]),  # M1 must NOT fire: health is not one of the three departments
    (17, "मेरे बिजली के बिल में गलत राशि आई है, कृपया जाँच करें।",
     "electricity", "Normal", []),
    (18, "हमारे इलाके में मच्छर बहुत हैं, कृपया दवा का छिड़काव करें।",
     "health", "Normal", []),
    (19, "Engal theruvula current kambi arunthu road la kedakku, pasanga vilayadra idam.",
     "electricity", "Critical", ["U1", "M2"]),
    (20, "Veetukkulla vellam vandhuduchu, vayasaana amma maatikittanga.",
     "revenue", "Critical", ["U9", "M2"]),
    (21, "Naalu naala thanni varala, lorry um varala.",
     "water_supply", "High", ["U10", "M1"]),
    # #22: URGENCY.md lists only U16, but "en paiyan" (my son) is the child cue the planner
    # added to the M2 list ("paiyan/ponnu", section 5 note), so M2 fires too.
    (22, "Theru naai en paiyana kadichiduchu, innum niraya naai suthudhu.",
     "health", "High", ["U16", "M2"]),
    (23, "Puthu water connection ku apply pannirukken, status sollunga.",
     "water_supply", "Normal", []),
    (24, "Community certificate ku apply panni rendu maasam aachu.",
     "revenue", "Normal", []),
]


@pytest.mark.parametrize("num,text,dept,level,fired", GUIDE, ids=[f"ex{g[0]}" for g in GUIDE])
def test_guide_examples(num, text, dept, level, fired):
    # Rules alone: model says Normal, so the level shows only what the rules did.
    result = apply_rules(text, dept, "Normal")
    assert result["fired"] == fired
    assert result["level"] == level


def test_guide_examples_cover_24():
    assert len(GUIDE) == 24


# ---- the reason text ------------------------------------------------------------------------

def _doc_reasons():
    """Read section 3's rule table from URGENCY.md: {id: reason}."""
    doc = (REPO_ROOT / "docs" / "URGENCY.md").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"^\| (U\d+) \| \w+ \| .*? \| (.*?) \| [\w, ]+ \|$", doc, re.M):
        out[m.group(1)] = m.group(2)
    return out


def test_reason_texts_copied_exactly_from_doc():
    doc = _doc_reasons()
    assert len(doc) == 21
    for rule in RULES:
        assert rule["reason"] == doc[rule["id"]], rule["id"]


def test_reason_is_the_fired_rule_reason():
    r = apply_rules("No drinking water in our street for 4 days", "water_supply", "Normal")
    assert r["reason"] == "Drinking water supply stopped: essential service out"


def test_no_rule_reason():
    r = apply_rules("Please resurface the road.", "roads", "Normal")
    assert r == {"level": "Normal", "reason": "Model judged this Normal; no rule matched",
                 "fired": []}
    r = apply_rules("Please resurface the road.", "roads", "High")
    assert r["reason"] == "Model judged this High; no rule matched"


def test_m2_suffix_on_existing_reason():
    r = apply_rules("A live wire has fallen near the school.", "electricity", "Normal")
    assert r["reason"] == "Live electric wire on the road: risk of electrocution (vulnerable person affected)"


def test_m2_alone_raises_normal_to_high_never_critical():
    r = apply_rules("Please build a wall for the school.", "roads", "Normal")
    assert r["level"] == "High" and r["fired"] == ["M2"]  # the known noisy rule (URGENCY.md s5)


def test_tie_goes_to_lowest_rule_id_and_u4_beats_u6_for_heart_attack():
    # "heart attack" matches both U4 and U6 (URGENCY.md s7); the medical reason must win.
    r = apply_rules("My father had a heart attack and the ambulance did not come.",
                    "health", "Normal")
    assert r["level"] == "Critical"
    assert "U4" in r["fired"] and "U6" in r["fired"]
    assert r["reason"] == "Medical emergency reported: needs care now"


# ---- modifier M1 ----------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "No water since three days.", "Power cut for a week.", "No water for many days.",
    "பல நாட்களாக தண்ணீர் இல்லை", "இரண்டு நாட்களாக", "कई दिनों से", "तीन दिन से", "5 दिन से",
    "rendu naala", "oru vaaram ah", "3 naal ah", "3 days ah",
])
def test_m1_fires_on_two_days_or_more(text):
    assert "M1" in apply_rules(text, "water_supply", "Normal")["fired"]


@pytest.mark.parametrize("text", [
    "No water since morning.", "No water for 5 hours.", "No water for 1 day.",
    "Fix it within 3 days please.", "No water since yesterday.",
])
def test_m1_does_not_fire_for_hours_or_one_day_or_deadlines(text):
    assert "M1" not in apply_rules(text, "water_supply", "Normal")["fired"]


def test_m1_raises_normal_only_for_three_departments():
    text = "The garbage has not been collected for 4 days."
    assert apply_rules(text, "sanitation", "Normal")["level"] == "High"
    assert apply_rules(text, "sanitation", "Normal")["reason"] == \
        "Essential service out for days: getting worse"
    for dept in ["roads", "health", "police", "revenue"]:
        assert apply_rules(text, dept, "Normal") ["level"] == "Normal"


# ---- known false alarms (URGENCY.md section 7): accepted under D4, documented honestly -------

@pytest.mark.parametrize("text,dept,rule", [
    ("The wire was fixed yesterday, thank you.", "electricity", None),  # no keyword: see below
    ("The live wire was fixed yesterday.", "electricity", "U1"),
    ("கம்பி சரி செய்யப்பட்டது, மின் கம்பி பிரச்சனை முடிந்தது", "electricity", "U1"),
    ("तार ठीक हो गया, नंगा तार हट गया", "electricity", "U1"),
    ("Last year there was a fire here.", "electricity", "U2"),
    ("A child may fall someday.", "roads", "M2"),
    ("I was shocked by my electric shock of a bill.", "electricity", "U1"),
    ("kambi arunthu sari pannitanga", "electricity", "U1"),
])
def test_known_false_alarms_do_fire(text, dept, rule):
    fired = apply_rules(text, dept, "Normal")["fired"]
    if rule is None:
        # A sentence about a fixed wire with no listed trigger word does not fire; the
        # section 7 examples fire only because they also contain a trigger phrase.
        assert fired == []
    else:
        assert rule in fired


# ---- substring traps (URGENCY.md section 7) -------------------------------------------------

def test_bare_tamil_solution_does_not_fire_u2():
    # தீர்வு ("solution") contains the letters of தீ ("fire"): must NOT fire.
    r = apply_rules("இந்த பிரச்சனைக்கு விரைவில் தீர்வு வேண்டும்.", "revenue", "Normal")
    assert "U2" not in r["fired"]
    assert r["level"] == "Normal"


def test_hindi_document_does_not_fire_diarrhoea():
    r = apply_rules("कृपया दस्तावेज़ और बुखार की रिपोर्ट देखें, कई लोग", "health", "Normal")
    assert "U5" in r["fired"]  # बुखार + कई लोग is a real U5 match; the document word is not
    assert "U5" not in apply_rules("दस्तावेज़ जमा करने कई लोग आए", "revenue", "Normal")["fired"]


def test_tamil_knife_stem_does_not_fire_inside_office_word():
    # "கத்தி" is inside "அலுவலகத்தில்" (in the office); only longer knife forms may fire U6.
    assert "U6" not in apply_rules("வார்டு அலுவலகத்தில் தெரிவித்தேன்.", "revenue", "Normal")["fired"]
    assert "U6" in apply_rules("அவன் கத்தியால் மிரட்டினான்.", "police", "Normal")["fired"]


def test_water_coming_with_low_pressure_does_not_fire_u10():
    r = apply_rules("Water is coming now, only low pressure.", "water_supply", "Normal")
    assert "U10" not in r["fired"]


def test_a_plus_b_rules_need_both_parts():
    # U5: symptom alone is not enough (U17 fires for fever instead of U5).
    assert apply_rules("Vomiting at home.", "health", "Normal")["fired"] == []
    r = apply_rules("Fever in every house of our lane.", "health", "Normal")
    assert r["fired"] == ["U5"] and r["level"] == "Critical"  # U17 is dropped when U5 fires
    # U14: street light alone stays Normal; with "dark" it is High.
    assert apply_rules("Street light not working on our road.", "electricity", "Normal")["level"] == "Normal"
    assert apply_rules("Street lights not working, the lane is dark.", "electricity", "Normal")["fired"] == ["U14"]
    # U20: certificate alone vs with a deadline.
    assert apply_rules("Certificate delayed.", "revenue", "Normal")["fired"] == []
    assert apply_rules("Certificate needed for admission.", "revenue", "Normal")["fired"] == ["U20"]


# ---- the D4 promise: rules only raise -------------------------------------------------------

def _sample_texts():
    """Every guide example, plus one text built from the first pattern of each rule."""
    texts = [g[1] for g in GUIDE] + ["", "hello", "Please resurface the road."]
    for rule in RULES:
        groups = rule["all"] if "all" in rule else [rule["any"]]
        for lang in ("en", "ta", "hi", "tanglish"):
            # one pattern from each group, in this language (variants "a/b" -> "a")
            parts = [g[lang][0].split("/")[0].rstrip("*") for g in groups]
            texts.append(" ".join(parts))
    return texts


@pytest.mark.parametrize("model_level", URGENCY)
@pytest.mark.parametrize("dept", ["water_supply", "roads", "health"])
def test_rules_never_lower_the_model_level(model_level, dept):
    for text in _sample_texts():
        result = apply_rules(text, dept, model_level)
        assert RANK[result["level"]] >= RANK[model_level], (text, result)
        assert result["reason"]  # every label carries a reason


def test_unknown_level_is_rejected():
    with pytest.raises(ValueError):
        apply_rules("x", "roads", "Urgent")
