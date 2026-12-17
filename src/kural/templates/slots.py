"""Place words used to fill the {st} (street) and {lm} (landmark) slots.

Every list has the same order in all four styles, so index 3 is the same place in English,
Tamil, Hindi and Tanglish. That is what lets a Tamil petition and an English petition be a
true duplicate: same street, same landmark, reworded.
All names are generic. No real people, phone numbers or addresses.
TODO(verify): native speaker to check the Tamil, Hindi and Tanglish spellings.
"""

STREETS = {
    "en": ["Temple Street", "3rd Cross Street", "Lake View Road", "Market Street", "Park Avenue",
           "Bazaar Street", "Station Road", "East Car Street", "Housing Board Colony", "Canal Bank Road"],
    "ta": ["கோயில் தெரு", "3வது குறுக்குத் தெரு", "ஏரிக்கரை சாலை", "சந்தைத் தெரு", "பூங்கா அவென்யூ",
           "பஜார் தெரு", "ரயில் நிலைய சாலை", "கிழக்கு ரத வீதி", "வீட்டு வசதி வாரியக் குடியிருப்பு", "கால்வாய்க்கரை சாலை"],
    "hi": ["मंदिर गली", "तीसरी क्रॉस स्ट्रीट", "लेक व्यू रोड", "मार्केट गली", "पार्क एवेन्यू",
           "बाज़ार गली", "स्टेशन रोड", "पूर्वी रथ गली", "हाउसिंग बोर्ड कॉलोनी", "नहर किनारा रोड"],
    "tanglish": ["Kovil Street", "3rd Cross Street", "Eri Karai Road", "Santhai Street", "Park Avenue",
                 "Bazaar Street", "Station Road", "Kizhakku Car Street", "Housing Board Colony", "Canal Bank Road"],
}

# Landmarks are whole "near X" phrases, because the word order differs per language.
LANDMARKS = {
    "en": ["near the bus stand", "near the temple", "near the market", "near the ration shop",
           "near the park", "near the community hall"],
    "ta": ["பேருந்து நிலையம் அருகே", "கோயில் அருகே", "சந்தை அருகே", "ரேஷன் கடை அருகே",
           "பூங்கா அருகே", "சமுதாயக் கூடம் அருகே"],
    "hi": ["बस स्टैंड के पास", "मंदिर के पास", "बाज़ार के पास", "राशन की दुकान के पास",
           "पार्क के पास", "सामुदायिक भवन के पास"],
    "tanglish": ["bus stand pakkathula", "kovil pakkathula", "market pakkathula", "ration kadai pakkathula",
                 "park pakkathula", "community hall pakkathula"],
}
