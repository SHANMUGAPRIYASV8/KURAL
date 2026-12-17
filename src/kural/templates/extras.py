"""Openers, closers and extra sentences. Words only; no urgency triggers except where noted.

TODO(verify): native speaker to check the Tamil, Hindi and Tanglish text.
"""

OPENERS = {
    "en": ["Respected sir,", "Dear sir/madam,", "Sir, please look into this.", "To the Commissioner,", "Sir,"],
    "ta": ["ஐயா,", "மதிப்பிற்குரிய ஐயா,", "வணக்கம் ஐயா,", "Respected Sir,", "Sir வணக்கம்,"],
    "hi": ["महोदय,", "माननीय महोदय,", "सर,", "Respected Sir,", "आदरणीय महोदय,"],
    "tanglish": ["Sir,", "Respected sir,", "Vanakkam sir,", "Sir please,", "Ayya,"],
}

CLOSERS = {
    "en": ["Kindly take action soon.", "Thank you.", "Please do the needful.", "Awaiting your reply.",
           "Thanks in advance."],
    "ta": ["நன்றி.", "உடனடி நடவடிக்கை எடுக்கவும்.", "Please action எடுக்கவும்.", "உங்கள் பதிலை எதிர்பார்க்கிறேன்.",
           "Thank you ஐயா."],
    "hi": ["धन्यवाद।", "कृपया शीघ्र कार्रवाई करें।", "Please जल्दी देखिए।", "आपके उत्तर की प्रतीक्षा है।",
           "Thanks सर।"],
    "tanglish": ["Thank you sir.", "Seekkiram action edunga please.", "Nandri.", "Reply ku waiting.",
                 "Please do the needful sir."],
}

# Extra sentences for Normal petitions. No duration words, no vulnerable-person words,
# because URGENCY.md M1 and M2 would raise them to High.
NORMAL_EXTRAS = {
    "en": ["I have already informed the ward office.", "This is not an emergency, but it needs attention.",
           "Residents of the area also want this done."],
    "ta": ["வார்டு அலுவலகத்தில் ஏற்கனவே தெரிவித்துள்ளேன்.", "இது அவசரம் இல்லை, ஆனால் கவனிக்க வேண்டும்.",
           "இப்பகுதி மக்களும் இதையே விரும்புகிறார்கள்."],
    "hi": ["मैंने वार्ड कार्यालय को पहले बता दिया है।", "यह आपातकाल नहीं है, पर ध्यान देना ज़रूरी है।",
           "इलाके के लोग भी यही चाहते हैं।"],
    "tanglish": ["Ward office la already sollitten.", "Idhu emergency illa, aana paakkanum.",
                 "Inga irukkura matravangalum idhaiyae ketkiraanga."],
}

# Extra sentences for High / Critical petitions. They name vulnerable people (M2 words) on purpose.
URGENT_EXTRAS = {
    "en": ["Small children and old people live in this area.", "We informed the local office earlier but nothing happened.",
           "Please act today, it is getting worse.", "A school is nearby and the children pass here daily."],
    "ta": ["இப்பகுதியில் குழந்தைகளும் முதியவர்களும் வசிக்கிறார்கள்.", "ஏற்கனவே அலுவலகத்தில் சொன்னோம், நடவடிக்கை இல்லை.",
           "இன்றே நடவடிக்கை எடுக்கவும், நிலைமை மோசமாகிறது.", "அருகில் பள்ளி உள்ளது, குழந்தைகள் தினமும் செல்கிறார்கள்."],
    "hi": ["इस इलाके में छोटे बच्चे और बुज़ुर्ग रहते हैं।", "हमने पहले दफ्तर में बताया था, कुछ नहीं हुआ।",
           "कृपया आज ही कार्रवाई करें, हालत बिगड़ रही है।", "पास में स्कूल है और बच्चे रोज़ यहाँ से गुज़रते हैं।"],
    "tanglish": ["Inga kozhandhai kuda vayasaanavanga um irukkaanga.", "Munnaadiye office la sonnom, onnum nadakkala.",
                 "Innaikae action edunga, nilamai mosamaaguthu.", "Pakkathula school irukku, pasanga daily inga poraanga."],
}

# Duration sentence, used only for High petitions about water, electricity or sanitation (M1).
DURATION_EXTRAS = {
    "en": "It has been like this for {n} days.",
    "ta": "{n} நாட்களாக இதே நிலை நீடிக்கிறது.",
    "hi": "{n} दिन से यही हाल है।",
    "tanglish": "{n} naala ithe nilamai dhaan.",
}

# Joins two problems in a multi-issue petition.
CONNECTORS = {
    "en": ["Also,", "In addition,", "Another problem:"],
    "ta": ["மேலும்,", "அதோடு,", "இன்னொரு பிரச்சனை:"],
    "hi": ["इसके अलावा,", "साथ ही,", "एक और समस्या:"],
    "tanglish": ["Matrum,", "Also,", "Innoru problem:"],
}

# Sentences that carry a fake phone or Aadhaar-style number. {num} is filled with random digits.
PHONE_SENTENCES = {
    "en": ["Call me on {num}.", "My phone number is {num}."],
    "ta": ["தொடர்புக்கு {num}.", "என் தொலைபேசி எண் {num}."],
    "hi": ["संपर्क: {num}।", "मेरा फोन नंबर {num} है।"],
    "tanglish": ["Contact number {num}.", "En phone number {num}."],
}
AADHAAR_SENTENCES = {
    "en": ["My Aadhaar number is {num}."],
    "ta": ["என் ஆதார் எண் {num}."],
    "hi": ["मेरा आधार नंबर {num} है।"],
    "tanglish": ["En Aadhaar number {num}."],
}
