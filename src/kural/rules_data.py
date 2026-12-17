"""Keyword data for the urgency rules, kept as plain Python so a teammate can edit it.

Source: docs/URGENCY.md sections 3, 4 and 5 (decision D16). Reason texts are copied EXACTLY from
section 3, because the deck promises every label carries that reason (a test compares them to
the doc).

How to read the patterns (the matching code is in urgency.py):
  * en / tanglish: matched on word boundaries, case-insensitive. A "/" inside a word lists
    spelling variants ("varala/varalai" means either). A trailing "*" lets the last word carry
    a suffix ("paiyan*" also matches "paiyana").
  * ta / hi: matched as plain substrings of the text. Only the LONGER listed forms are used,
    never a bare short stem such as தீ ("fire"), which sits inside தீர்வு ("solution"). (7)
  * Every rule lists all four languages and the engine checks all of them on every petition,
    because petitions mix languages.
  * "any": the rule fires if any pattern in any language matches.
    "all": the rule fires only if EVERY group matches (the "A + B" rules U5, U14, U20).
    "suppressed_by": the rule is dropped when one of the listed rules fired (U17 needs "no many-people cue").

TODO(verify): native speaker to check every ta / hi / tanglish entry (same note as URGENCY.md).
Entries marked ADDED are not in URGENCY.md section 4 but are needed by its own section 8 examples
or section 3 wording; they are listed in the builder report.
"""

# Words that contain a trigger word but mean something else. They are blanked out of the text
# before the ta / hi substring matching. Hindi "दस्तावेज़" (document) contains "दस्त" (diarrhoea).
# ADDED: not in URGENCY.md; found while checking substring risks (section 7).
MASKED_WORDS = ["दस्तावेज़", "दस्तावेज"]

RULES = [
    {
        "id": "U1", "level": "Critical",
        "reason": "Live electric wire on the road: risk of electrocution",
        "any": {
            "en": ["live wire", "wire fallen", "wire cut", "hanging wire", "electric shock",
                   # ADDED: example #1 says "live electric wire ... has fallen"
                   "live electric wire", "electric wire has fallen", "wire has fallen"],
            "ta": ["மின்கம்பி அறுந்து", "மின் கம்பி", "மின்சாரம் பாய்கிறது", "ஷாக்"],
            "hi": ["बिजली का तार गिरा", "तार टूटकर", "नंगा तार", "करंट"],
            "tanglish": ["current kambi", "karent kambi", "kambi arunthu/arundhu/aruntu",
                         "shock adikuthu/adikudhu"],
        },
    },
    {
        "id": "U2", "level": "Critical",
        "reason": "Fire or sparking reported: risk to life and property",
        "any": {
            "en": ["fire", "transformer burst", "transformer blast", "sparks",
                   "smoke from meter",
                   # ADDED: section 3 says "sparking or smoking"
                   "sparking", "spark"],
            "ta": ["தீப்பிடித்து", "தீ விபத்து", "டிரான்ஸ்பார்மர் வெடித்து", "தீப்பொறி"],
            "hi": ["आग लग", "ट्रांसफार्मर फटा", "चिंगारी", "धुआं", "धुआँ"],
            "tanglish": ["thee pidichu", "theepidichu", "transformer vedichu/vedichiduchu",
                         "spark varuthu/varudhu", "pugai"],
        },
    },
    {
        "id": "U3", "level": "Critical",
        "reason": "Sewage mixing with drinking water: risk of disease outbreak",
        "any": {
            "en": ["sewage in drinking water", "drain water mixing", "dirty smelly tap water",
                   "worms in water",
                   # ADDED: example #2 says "Drain water is mixing with our drinking water"
                   "drain water is mixing",
                   # ADDED 17 Dec after the AI-drafted test set (EVAL.md): everyday wording the lists missed
                   "mixing with drinking water", "mixing with our drinking water",
                   "mixing into the drinking water", "mixing into our drinking water"],
            "ta": ["குடிநீரில் கழிவுநீர் கலந்து", "சாக்கடை நீர் கலக்கிறது", "நாற்றம்", "புழு",
                   # ADDED 17 Dec after the AI-drafted test set (EVAL.md): everyday wording the lists missed
                   "குடிநீரோடு கலக்", "குடிநீருடன் கலக்", "குடிநீரில் கலக்", "கழிவுநீர் கலக்",
                   "சாக்கடைத் தண்ணி கலந்து", "சாக்கடை தண்ணி கலந்து"],
            "hi": ["पीने के पानी में नाली का पानी", "गंदा पानी मिल", "बदबूदार पानी", "कीड़े",
                   # ADDED 17 Dec after the AI-drafted test set (EVAL.md): everyday wording the lists missed
                   "पीने के पानी में मिल", "नाली का पानी मिल", "सीवर का पानी मिल"],
            "tanglish": ["kudineer la saakkadai/sakkadai thanni", "kalivu neer kalanthu/kalandhu",
                         "thanni naaruthu/narudhu", "pulu", "puzhu"],
        },
    },
    {
        "id": "U4", "level": "Critical",
        "reason": "Medical emergency reported: needs care now",
        "any": {
            "en": ["unconscious", "fainted", "heart attack", "chest pain", "bleeding",
                   "snake bite", "ambulance not came",
                   # ADDED: ordinary English forms of the same phrases
                   "snakebite", "ambulance did not come", "ambulance not coming"],
            "ta": ["மயக்கம்", "நெஞ்சு வலி", "ரத்தம்", "பாம்பு கடித்து", "ஆம்புலன்ஸ் வரவில்லை"],
            "hi": ["बेहोश", "दिल का दौरा", "सीने में दर्द", "खून बह", "सांप ने काटा",
                   "एम्बुलेंस नहीं आई"],
            "tanglish": ["mayakkam", "mayakam", "nenju vali", "ratham", "raththam",
                         "paambu kadichu", "ambulance varala/varalai"],
        },
    },
    {
        "id": "U5", "level": "Critical",
        "reason": "Many people falling ill in one area: possible outbreak",
        "all": [
            {   # A: a symptom word
                "en": ["vomiting", "diarrhoea", "diarrhea", "loose motion", "cholera", "fever",
                       "dengue"],
                "ta": ["வாந்தி", "வயிற்றுப்போக்கு", "காய்ச்சல்", "டெங்கு", "காலரா"],
                "hi": ["उल्टी", "दस्त", "बुखार", "डेंगू", "हैजा"],
                "tanglish": ["vaanthi", "vandhi", "loose motion", "kaaichal/kaichal/kaychal",
                             "dengue"],
            },
            {   # B: a "many people" cue
                "en": ["many people", "every house", "whole street"],
                "ta": ["பலருக்கு", "எல்லா வீட்டிலும்"],
                "hi": ["कई लोग", "हर घर में"],
                "tanglish": ["niraya per", "ellarukkum", "ella veetlayum"],
            },
        ],
    },
    {
        "id": "U6", "level": "Critical",
        "reason": "Violence or threat to a person reported: safety at risk",
        "any": {
            # "attack" is ADDED on purpose: URGENCY.md section 7 says "heart attack" also
            # matches U6, and U4 wins the reason because it has the lower id.
            "en": ["beating", "attacked", "attack", "knife", "threatening to kill",
                   "child missing", "kidnapped",
                   # ADDED: section 3 wording ("death threat", "missing child")
                   "death threat", "missing child", "kidnap",
                   # ADDED 17 Dec after the AI-drafted test set (EVAL.md): everyday wording the lists missed
                   "daughter is missing", "son is missing", "child is missing",
                   "daughter has not come home", "son has not come home"],
            # "கத்தி" (knife) alone is NOT used: it sits inside common endings such as
            # "அலுவலகத்தில்" (in the office). Longer forms are used instead. CHANGED from section 4.
            "ta": ["தாக்கினார்கள்", "அடித்து", "கத்தியால்", "கத்தியை", "கத்தியுடன்",
                   "கத்தி காட்டி", "கொலை மிரட்டல்", "குழந்தை காணவில்லை",
                   # ADDED 17 Dec after the AI-drafted test set (EVAL.md): everyday wording the lists missed
                   "குழந்தையைக் காணவில்லை", "மகளைக் காணவில்லை", "மகனைக் காணவில்லை",
                   "குழந்தையைக் காணோம்", "பொண்ணைக் காணோம்", "பையனைக் காணோம்"],
            "hi": ["मारपीट", "चाकू", "जान से मारने की धमकी", "बच्चा लापता", "अपहरण",
                   # ADDED 17 Dec after the AI-drafted test set (EVAL.md): everyday wording the lists missed
                   "बेटी नहीं मिल", "बेटा नहीं मिल", "बच्चा नहीं मिल", "बच्ची नहीं मिल",
                   "बेटी लापता", "बेटा लापता", "बच्ची लापता"],
            "tanglish": ["adichitanga", "adichu", "kathi", "kolai mirattal",
                         "kozhandhai/kulanthai kaanom/kaanavillai"],
        },
    },
    {
        "id": "U7", "level": "Critical",
        "reason": "Open manhole or pit on a public path: risk of falling",
        "any": {
            "en": ["open manhole", "manhole without lid", "manhole without a lid",
                   "uncovered drain", "open pit",
                   # ADDED 17 Dec after the AI-drafted test set (EVAL.md): everyday wording the lists missed
                   "no cover slab", "without a cover slab", "without cover slab",
                   "drain without a lid", "drain without lid", "drain has no lid"],
            "ta": ["மூடி இல்லாத மேன்ஹோல்", "திறந்த சாக்கடை", "குழி",
                   # ADDED 17 Dec after the AI-drafted test set (EVAL.md): everyday wording the lists missed
                   "மூடி இல்லாத சாக்கடை", "மூடி இல்லாத கால்வாய்", "சாக்கடைக்கு மூடி இல்ல"],
            "hi": ["खुला मैनहोल", "ढक्कन नहीं", "खुला गड्ढा",
                   # ADDED 17 Dec after the AI-drafted test set (EVAL.md): everyday wording the lists missed
                   "खुला नाला", "बिना ढक्कन"],
            "tanglish": ["manhole moodi illa/illama", "open saakkadai", "kuzhi", "kuli"],
        },
    },
    {
        "id": "U8", "level": "Critical",
        "reason": "Wall, tree or pole about to fall: risk of injury",
        "any": {
            "en": ["wall about to fall", "building cracked", "tree about to fall", "tree fell",
                   "pole leaning"],
            "ta": ["சுவர் இடிந்து", "விழும் நிலையில்", "மரம் சாய்ந்து", "கம்பம் சாய்ந்து"],
            "hi": ["दीवार गिरने वाली", "पेड़ गिरने वाला", "पेड़ गिर गया", "खंभा झुका"],
            "tanglish": ["suvar idinju/idinchu", "maram saanju/saainju", "kambam saanju",
                         "vizhura/vilura nilamai"],
        },
    },
    {
        "id": "U9", "level": "Critical",
        "reason": "Flood water inside homes: people may be trapped",
        "any": {
            "en": ["water entered houses", "flood", "stranded", "waist-deep water",
                   "waist deep water",
                   # ADDED: ordinary English forms
                   "water entered the house", "water entered homes",
                   # ADDED 17 Dec after the AI-drafted test set (EVAL.md): everyday wording the lists missed
                   "water inside our house", "water inside the house", "water inside houses",
                   "water inside our homes"],
            "ta": ["வீட்டுக்குள் தண்ணீர்", "வெள்ளம்", "சிக்கி",
                   # ADDED 17 Dec after the AI-drafted test set (EVAL.md): everyday wording the lists missed
                   "வீட்டுக்குள்ள தண்ணி", "வீட்டுக்குள்ளே தண்ணீர்", "வீட்டுக்குள்ள இடுப்பளவு",
                   "வீடுகளுக்குள் தண்ணீர்", "இடுப்பளவு தண்ணி", "இடுப்பளவு தண்ணீர்"],
            "hi": ["घरों में पानी घुस", "बाढ़", "फंसे",
                   # ADDED 17 Dec after the AI-drafted test set (EVAL.md): everyday wording the lists missed
                   "घर में पानी घुस", "घर के अंदर पानी", "कमर तक पानी"],
            "tanglish": ["veetukkulla/veetukulla thanni", "vellam", "maatikittom/maatikitom"],
        },
    },
    {
        "id": "U10", "level": "High",
        "reason": "Drinking water supply stopped: essential service out",
        "any": {
            "en": ["no water", "water not coming", "no drinking water", "tanker not came",
                   # ADDED: ordinary English forms
                   "water is not coming", "tanker did not come", "tanker not coming"],
            "ta": ["தண்ணீர் வரவில்லை", "குடிநீர் இல்லை", "லாரி வரவில்லை"],
            "hi": ["पानी नहीं आ रहा", "पानी की सप्लाई बंद", "टैंकर नहीं आया"],
            "tanglish": ["thanni varala/varalai/varla", "kudineer illa", "lorry/tanker varala"],
        },
    },
    {
        "id": "U11", "level": "High",
        "reason": "Water pipe burst: supply loss getting worse",
        "any": {
            "en": ["pipe burst", "pipeline leak", "water wasting on road"],
            "ta": ["குழாய் உடைந்து", "தண்ணீர் வீணாக"],
            "hi": ["पाइप फट गया", "पाइपलाइन लीक", "पानी बर्बाद"],
            "tanglish": ["pipe odanju/udanju/odainju", "thanni veena poguthu/pogudhu"],
        },
    },
    {
        "id": "U12", "level": "High",
        "reason": "Power cut in the area: essential service out",
        "any": {
            "en": ["power cut", "no current", "no electricity", "no power"],
            "ta": ["மின்வெட்டு", "மின்சாரம் இல்லை", "கரண்ட் இல்லை"],
            "hi": ["बिजली नहीं", "बिजली कटौती", "लाइट नहीं"],
            "tanglish": ["current illa", "karent illa", "power cut",
                         "current poyiduchu/poyirchu"],
        },
    },
    {
        "id": "U13", "level": "High",
        "reason": "Road cave-in or deep pothole: accidents likely",
        "any": {
            "en": ["road caved in", "sinkhole", "big pothole", "deep pothole", "accident",
                   "accidents"],
            "ta": ["சாலை உள்வாங்கி", "பெரிய பள்ளம்", "விபத்து"],
            "hi": ["सड़क धंस गई", "बड़ा गड्ढा", "हादसा", "दुर्घटना"],
            "tanglish": ["road ulvaangi/ulvangiduchu", "periya pallam",
                         "accident aaguthu/aagudhu", "bike vilundhuchu"],
        },
    },
    {
        "id": "U14", "level": "High",
        "reason": "Street lights out on the whole stretch: unsafe at night",
        "all": [
            {   # A: street lights not working
                "en": ["street light not working", "street lights not working",
                       "street light is not working", "street lights are not working",
                       "street light out", "street lights out", "streetlight not working",
                       "streetlights not working", "street lights off"],
                "ta": ["தெருவிளக்கு எரியவில்லை", "தெரு விளக்கு எரியவில்லை"],
                "hi": ["स्ट्रीट लाइट बंद"],
                "tanglish": ["street light eriyala/eriyalai", "theru vilakku eriyala/eriyalai"],
            },
            {   # B: dark / unsafe / whole street
                "en": ["dark", "unsafe", "whole street"],
                "ta": ["இருட்டு"],
                "hi": ["अंधेरा"],
                "tanglish": ["iruttu", "irutta irukku"],
            },
        ],
    },
    {
        "id": "U15", "level": "High",
        "reason": "Drain overflowing onto the street: health risk growing",
        "any": {
            "en": ["drain overflowing", "sewage on road", "blocked drain",
                   # ADDED: ordinary English forms
                   "drain overflow", "drain is overflowing", "sewage on the road"],
            "ta": ["சாக்கடை நிரம்பி வழிகிறது", "கழிவுநீர் தேங்கி"],
            "hi": ["नाली ओवरफ्लो", "नाली का पानी सड़क पर"],
            "tanglish": ["saakkadai/sakkadai overflow", "saakkadai/sakkadai thanni road la",
                         "drainage block"],
        },
    },
    {
        "id": "U16", "level": "High",
        "reason": "Dog bite reported: needs anti-rabies care",
        "any": {
            "en": ["dog bite", "dog bit", "stray dog attacked",
                   # ADDED: ordinary English forms
                   "dog bites", "bitten by a dog", "bitten by dog"],
            "ta": ["நாய் கடித்து", "தெருநாய்"],
            "hi": ["कुत्ते ने काटा", "आवारा कुत्ते"],
            "tanglish": ["naai kadichu/kadichiduchu", "theru naai"],
        },
    },
    {
        "id": "U17", "level": "High",
        "reason": "Fever or dengue case reported: disease may spread",
        "suppressed_by": ["U5"],  # "no many-people cue": U5 (Critical) takes over when it fires
        "any": {
            "en": ["dengue", "malaria", "high fever"],
            "ta": ["டெங்கு", "மலேரியா", "காய்ச்சல்"],
            "hi": ["डेंगू", "मलेरिया", "तेज़ बुखार"],
            "tanglish": ["dengue", "malaria", "kaaichal/kaichal/kaychal"],
        },
    },
    {
        "id": "U18", "level": "High",
        "reason": "Health centre without doctor or medicine: patients turned away",
        "any": {
            "en": ["no doctor", "no medicine", "health centre closed", "phc closed",
                   # ADDED: ordinary English forms
                   "no doctors", "no medicines", "health center closed"],
            "ta": ["மருத்துவர் இல்லை", "மருந்து இல்லை", "சுகாதார நிலையம் மூடி"],
            "hi": ["डॉक्टर नहीं", "दवा नहीं", "स्वास्थ्य केंद्र बंद"],
            "tanglish": ["doctor illa", "marunthu/marundhu illa", "phc moodi/moodiruku"],
        },
    },
    {
        "id": "U19", "level": "High",
        "reason": "Repeated theft or harassment reported: residents feel unsafe",
        "any": {
            "en": ["theft", "chain snatching", "harassment", "eve teasing", "drunkards",
                   # ADDED: singular / plural forms
                   "thefts", "drunkard"],
            "ta": ["திருட்டு", "செயின் பறிப்பு", "குடிகாரர்கள் தொல்லை", "கேலி"],
            "hi": ["चोरी", "चेन छीन", "छेड़छाड़", "शराबी"],
            "tanglish": ["thiruttu", "chain parippu/parichitanga", "kudikaranga thollai",
                         "kindal"],
        },
    },
    {
        "id": "U20", "level": "High",
        "reason": "Certificate needed before a deadline: delay will cause loss",
        "all": [
            {   # A: a certificate
                "en": ["certificate"],
                "ta": ["சான்றிதழ்"],
                "hi": ["प्रमाण पत्र", "प्रमाणपत्र"],
                "tanglish": ["certificate"],
            },
            {   # B: a deadline
                "en": ["exam", "examination", "admission", "last date", "scholarship",
                       "deadline"],
                "ta": ["கடைசி தேதி", "சேர்க்கை", "தேர்வு"],
                "hi": ["आखिरी तारीख", "दाखिला", "परीक्षा"],
                "tanglish": ["kadaisi thethi/thedhi", "last date", "admission", "exam"],
            },
        ],
    },
    {
        "id": "U21", "level": "High",
        "reason": "Eviction or land grab threatened: family may lose home",
        "any": {
            "en": ["eviction notice", "demolish", "encroachment", "land grabbed",
                   # ADDED: section 3 wording
                   "demolition", "land grab", "encroached"],
            "ta": ["ஆக்கிரமிப்பு", "வெளியேற்ற", "இடிக்க"],
            "hi": ["कब्ज़ा", "बेदखली", "घर तोड़ने का नोटिस"],
            "tanglish": ["aakramippu/akramippu", "veetai idikka", "kaali panna sollranga"],
        },
    },
]

# ---------------------------------------------------------------------------------------
# M1: the problem has lasted 2 days or more (URGENCY.md section 5, D16)
# ---------------------------------------------------------------------------------------
M1_DEPARTMENTS = ["water_supply", "electricity", "sanitation"]
M1_REASON = "Essential service out for days: getting worse"

# Number words, per language. Digits ("3") are handled in the code. Every value is 2 or more
# because "one day" must not fire (ASSUMPTION: the 2-day line, confirmed in D16).
NUMBER_WORDS = {
    "en": {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
           "nine": 9, "ten": 10, "eleven": 11, "twelve": 12},
    "ta": {"இரண்டு": 2, "மூன்று": 3, "நான்கு": 4, "ஐந்து": 5, "ஆறு": 6, "ஏழு": 7,
           "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10},
    "hi": {"दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "सात": 7, "आठ": 8,
           "नौ": 9, "दस": 10},
    "tanglish": {"rendu": 2, "moonu": 3, "naalu": 4, "anju": 5, "aaru": 6, "ezhu": 7,
                 "yezhu": 7, "ettu": 8, "onbadhu": 9, "pathu": 10},
}

# What may follow a number. Hours are deliberately absent: "since morning" does not count.
# ASSUMPTION: weeks and months are added after a number because they are clearly 2+ days.
NUMBER_UNITS = {
    "en": ["days", "weeks", "months"],
    "ta": ["நாட்களாக", "நாளாக", "வாரமாக", "மாதமாக"],
    "hi": ["दिन से", "दिनों से", "हफ्ते से", "हफ़्ते से", "सप्ताह से", "महीने से"],
    "tanglish": ["naal", "naala", "naalaa", "days", "vaaram", "maasam"],
}

# Phrases that fire on their own (no number needed): "a week", "many days".
FIXED_PHRASES = {
    "en": ["for a week", "for one week", "for weeks", "since last week", "for many days",
           "for several days"],
    "ta": ["ஒரு வாரமாக", "பல நாட்களாக"],
    "hi": ["एक हफ्ते से", "एक हफ़्ते से", "कई दिनों से"],
    "tanglish": ["oru vaaram", "vaaram ah", "vaaram aa"],
}

# English: "within 3 days" or "in 3 days" is a deadline asked for, not a duration suffered.
# ADDED: not in URGENCY.md.
EN_NOT_DURATION_BEFORE = ["within", "in", "after", "next", "than"]

# ---------------------------------------------------------------------------------------
# M2: a vulnerable person is affected (URGENCY.md section 5). Raises Normal to High only.
# ---------------------------------------------------------------------------------------
M2_SUFFIX = " (vulnerable person affected)"
# ASSUMPTION: URGENCY.md gives no reason text for M2 on its own (no other rule fired), so this
# wording is ours.
M2_ALONE_REASON = "Vulnerable person affected: treated as High"

M2_CUES = {
    "en": ["child", "children", "kids", "baby", "school", "elderly", "old man", "old woman",
           "pregnant", "disabled", "patient", "hospital"],
    "ta": ["குழந்தை", "பள்ளி", "முதியவர்", "வயதானவர்", "கர்ப்பிணி", "மாற்றுத்திறனாளி",
           "நோயாளி", "மருத்துவமனை"],  # "குழந்தை" also covers குழந்தைகள்
    "hi": ["बच्चा", "बच्चे", "स्कूल", "बुज़ुर्ग", "गर्भवती", "विकलांग", "दिव्यांग", "मरीज़",
           "अस्पताल",
           # ADDED: other common forms of "child"
           "बच्चों", "बच्ची"],
    "tanglish": ["kozhandhai/kulanthai/kuzhandhai*", "pasanga",
                 "paiyan*", "ponnu*",  # our addition; may also mean an adult child
                 "school", "vayasaanavanga", "vayasaana", "paati", "thatha", "pregnant",
                 "karbini", "maatru thiranali", "patient", "hospital", "aaspathri"],
}
