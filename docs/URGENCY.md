# URGENCY: the rule list for Critical / High / Normal
> **What:** the urgency levels, every rule (id, level, trigger, exact reason text, usual department), trigger words in en / ta / hi / tanglish, the duration and vulnerable-person modifiers, false-alarm notes, and 24 guide examples.
> **Read when:** building the generator, the urgency engine, or writing test petitions
> **Cap:** 200 lines.

**These examples and keyword lists are a GUIDE, not test data.** The 80-petition test set must be written by a human teammate in their own words, never copied or adapted from this file (D6), or test scores would be inflated.
All Tamil, Hindi and Tanglish words here were written by Claude, not by a native speaker: `TODO(verify): native speaker to check` applies to every non-English cell until a teammate ticks it in "Open" below.

## 1. Levels
- **Critical:** danger to life or health right now (live wire, fire, sewage in drinking water, medical emergency, violence, someone can fall in and be hurt).
- **High:** an essential service is out, or the problem is getting worse (no water, power cut, sewage on the street, road cave-in, a dog bite).
- **Normal:** everything else (requests, paperwork, small repairs, one-off nuisances).

## 2. How the engine combines model and rules (D4)
1. The classifier predicts a level `L_model` from the text.
2. Every rule below is checked. Each rule that fires gives a level; take the highest, `L_rules`. Modifiers M1/M2 (section 4) can raise a Normal to High.
3. **Final level = the higher of `L_model` and `L_rules`. Rules only raise the model's level, never lower it,** because a missed emergency costs more than a false alarm (D4).
4. `urgency_reason` = the reason text of the highest rule that fired (tie: the lowest rule id). If no rule fired, the reason is `Model judged this <level>; no rule matched`. Confirmed (D16). When the model's level is above every rule's level, the reason is `Model judged this <level>; rule matched: <rule reason>`; when only M2 fires, `Vulnerable person affected: treated as High` (engine choices, 17 Dec).
5. Rules never change the department. The "Usual dept" column only helps the generator write realistic petitions.

## 3. Rule table
Normal has no rules: it is what is left when nothing fires and the model says Normal.

| Id | Level | Fires when the petition says… | Reason text (output exactly) | Usual dept |
|---|---|---|---|---|
| U1 | Critical | an electric wire is fallen, cut, hanging low or "live" | Live electric wire on the road: risk of electrocution | electricity |
| U2 | Critical | fire, a transformer or meter burst, sparking or smoking | Fire or sparking reported: risk to life and property | electricity |
| U3 | Critical | sewage or drain water is mixing into drinking or tap water | Sewage mixing with drinking water: risk of disease outbreak | water_supply, sanitation |
| U4 | Critical | a person is unconscious, bleeding, has chest pain or a snake bite, or the ambulance did not come | Medical emergency reported: needs care now | health |
| U5 | Critical | a symptom word (vomiting, diarrhoea, fever, cholera, dengue) AND a "many people" cue | Many people falling ill in one area: possible outbreak | health |
| U6 | Critical | assault in progress, a knife, a death threat, a missing or kidnapped child | Violence or threat to a person reported: safety at risk | police |
| U7 | Critical | an open manhole, a drain without a lid, or an open pit on a path people use | Open manhole or pit on a public path: risk of falling | sanitation, roads |
| U8 | Critical | a wall, building, tree or electric pole is about to fall or has fallen on something | Wall, tree or pole about to fall: risk of injury | roads, electricity, revenue |
| U9 | Critical | flood water inside homes, people stranded | Flood water inside homes: people may be trapped | revenue |
| U10 | High | no water supply at all, tanker did not come | Drinking water supply stopped: essential service out | water_supply |
| U11 | High | a water pipe burst or a big leak wasting water | Water pipe burst: supply loss getting worse | water_supply |
| U12 | High | power cut, no current in a house or area | Power cut in the area: essential service out | electricity |
| U13 | High | road caved in, a big or deep pothole, accidents happening | Road cave-in or deep pothole: accidents likely | roads |
| U14 | High | street lights out AND "dark" or "unsafe" or "whole street" | Street lights out on the whole stretch: unsafe at night | electricity |
| U15 | High | a drain overflowing, sewage standing on the road | Drain overflowing onto the street: health risk growing | sanitation |
| U16 | High | a dog bite, a stray dog attacked someone | Dog bite reported: needs anti-rabies care | health |
| U17 | High | a single fever, dengue or malaria case (no "many people" cue) | Fever or dengue case reported: disease may spread | health |
| U18 | High | no doctor, no medicine, or the health centre closed | Health centre without doctor or medicine: patients turned away | health |
| U19 | High | theft, chain snatching, harassment, drunk nuisance (repeated or ongoing) | Repeated theft or harassment reported: residents feel unsafe | police |
| U20 | High | a certificate is pending AND a deadline (exam, admission, last date, scholarship) | Certificate needed before a deadline: delay will cause loss | revenue |
| U21 | High | an eviction notice, a demolition threat, or land being grabbed or encroached | Eviction or land grab threatened: family may lose home | revenue |

ASSUMPTION: flood relief (U9) goes to revenue, because Tamil Nadu runs disaster relief through its revenue department. `TODO(verify):` add a source to `docs/SOURCES.md` or change the dept.
ASSUMPTION: street lights (U14) go to electricity and stray dogs (U16) to health, because our 7 labels have no municipal-services label.

## 4. Trigger words per rule
Match whole words or listed stems, case-insensitive, after Unicode normalisation. Tanglish lists common spelling variants separated by `/`. Every ta, hi and tanglish cell: `TODO(verify): native speaker to check` (spelling, and whether it is the most common form).

| Id | en | ta (Tamil script) | hi (Devanagari) | tanglish |
|---|---|---|---|---|
| U1 | live wire, wire fallen, wire cut, hanging wire, electric shock | மின்கம்பி அறுந்து, மின் கம்பி, மின்சாரம் பாய்கிறது, ஷாக் | बिजली का तार गिरा, तार टूटकर, नंगा तार, करंट | current kambi/karent kambi, kambi arunthu/arundhu/aruntu, shock adikuthu/adikudhu |
| U2 | fire, transformer burst, transformer blast, sparks, smoke from meter | தீப்பிடித்து, தீ விபத்து, டிரான்ஸ்பார்மர் வெடித்து, தீப்பொறி | आग लग, ट्रांसफार्मर फटा, चिंगारी, धुआं | thee pidichu/theepidichu, transformer vedichu/vedichiduchu, spark varuthu/varudhu, pugai |
| U3 | sewage in drinking water, drain water mixing, dirty smelly tap water, worms in water | குடிநீரில் கழிவுநீர் கலந்து, சாக்கடை நீர் கலக்கிறது, நாற்றம், புழு | पीने के पानी में नाली का पानी, गंदा पानी मिल, बदबूदार पानी, कीड़े | kudineer la saakkadai/sakkadai thanni, kalivu neer kalanthu/kalandhu, thanni naaruthu/narudhu, pulu/puzhu |
| U4 | unconscious, fainted, heart attack, chest pain, bleeding, snake bite, ambulance not came | மயக்கம், நெஞ்சு வலி, ரத்தம், பாம்பு கடித்து, ஆம்புலன்ஸ் வரவில்லை | बेहोश, दिल का दौरा, सीने में दर्द, खून बह, सांप ने काटा, एम्बुलेंस नहीं आई | mayakkam/mayakam, nenju vali, ratham/raththam, paambu kadichu, ambulance varala/varalai |
| U5 | vomiting, diarrhoea, loose motion, cholera, fever, dengue + many people, every house, whole street | வாந்தி, வயிற்றுப்போக்கு, காய்ச்சல், டெங்கு, காலரா + பலருக்கு, எல்லா வீட்டிலும் | उल्टी, दस्त, बुखार, डेंगू, हैजा + कई लोग, हर घर में | vaanthi/vandhi, loose motion, kaaichal/kaichal/kaychal, dengue + niraya per, ellarukkum, ella veetlayum |
| U6 | beating, attacked, knife, threatening to kill, child missing, kidnapped | தாக்கினார்கள், அடித்து, கத்தியால் / கத்தியை / கத்தியுடன் / கத்தி காட்டி (never bare கத்தி: it sits inside அலுவலகத்தில், "in the office"), கொலை மிரட்டல், குழந்தை காணவில்லை | मारपीट, चाकू, जान से मारने की धमकी, बच्चा लापता, अपहरण | adichitanga/adichu, kathi, kolai mirattal, kozhandhai/kulanthai kaanom/kaanavillai |
| U7 | open manhole, manhole without lid, uncovered drain, open pit | மூடி இல்லாத மேன்ஹோல், திறந்த சாக்கடை, குழி | खुला मैनहोल, ढक्कन नहीं, खुला गड्ढा | manhole moodi illa/illama, open saakkadai, kuzhi/kuli |
| U8 | wall about to fall, building cracked, tree about to fall, tree fell, pole leaning | சுவர் இடிந்து, விழும் நிலையில், மரம் சாய்ந்து, கம்பம் சாய்ந்து | दीवार गिरने वाली, पेड़ गिरने वाला, पेड़ गिर गया, खंभा झुका | suvar idinju/idinchu, maram saanju/saainju, kambam saanju, vizhura/vilura nilamai |
| U9 | water entered houses, flood, stranded, waist-deep water | வீட்டுக்குள் தண்ணீர், வெள்ளம், சிக்கி | घरों में पानी घुस, बाढ़, फंसे | veetukkulla/veetukulla thanni, vellam, maatikittom/maatikitom |
| U10 | no water, water not coming, no drinking water, tanker not came | தண்ணீர் வரவில்லை, குடிநீர் இல்லை, லாரி வரவில்லை | पानी नहीं आ रहा, पानी की सप्लाई बंद, टैंकर नहीं आया | thanni varala/varalai/varla, kudineer illa, lorry/tanker varala |
| U11 | pipe burst, pipeline leak, water wasting on road | குழாய் உடைந்து, தண்ணீர் வீணாக | पाइप फट गया, पाइपलाइन लीक, पानी बर्बाद | pipe odanju/udanju/odainju, thanni veena poguthu/pogudhu |
| U12 | power cut, no current, no electricity, no power | மின்வெட்டு, மின்சாரம் இல்லை, கரண்ட் இல்லை | बिजली नहीं, बिजली कटौती, लाइट नहीं | current illa/karent illa, power cut, current poyiduchu/poyirchu |
| U13 | road caved in, sinkhole, big pothole, deep pothole, accident | சாலை உள்வாங்கி, பெரிய பள்ளம், விபத்து | सड़क धंस गई, बड़ा गड्ढा, हादसा, दुर्घटना | road ulvaangi/ulvangiduchu, periya pallam, accident aaguthu/aagudhu, bike vilundhuchu |
| U14 | street lights not working + dark, unsafe, whole street | தெருவிளக்கு எரியவில்லை + இருட்டு | स्ट्रीट लाइट बंद + अंधेरा | street light/theru vilakku eriyala/eriyalai + iruttu/irutta irukku |
| U15 | drain overflowing, sewage on road, blocked drain | சாக்கடை நிரம்பி வழிகிறது, கழிவுநீர் தேங்கி | नाली ओवरफ्लो, नाली का पानी सड़क पर | saakkadai/sakkadai overflow, saakkadai thanni road la, drainage block |
| U16 | dog bite, dog bit, stray dog attacked | நாய் கடித்து, தெருநாய் | कुत्ते ने काटा, आवारा कुत्ते | naai kadichu/kadichiduchu, theru naai |
| U17 | dengue, malaria, high fever | டெங்கு, மலேரியா, காய்ச்சல் | डेंगू, मलेरिया, तेज़ बुखार | dengue, malaria, kaaichal/kaichal/kaychal |
| U18 | no doctor, no medicine, health centre closed, PHC closed | மருத்துவர் இல்லை, மருந்து இல்லை, சுகாதார நிலையம் மூடி | डॉक्टर नहीं, दवा नहीं, स्वास्थ्य केंद्र बंद | doctor illa, marunthu/marundhu illa, PHC moodi/moodiruku |
| U19 | theft, chain snatching, harassment, eve teasing, drunkards | திருட்டு, செயின் பறிப்பு, குடிகாரர்கள் தொல்லை, கேலி | चोरी, चेन छीन, छेड़छाड़, शराबी | thiruttu, chain parippu/parichitanga, kudikaranga thollai, kindal |
| U20 | certificate + exam, admission, last date, scholarship | சான்றிதழ் + கடைசி தேதி, சேர்க்கை, தேர்வு | प्रमाण पत्र + आखिरी तारीख, दाखिला, परीक्षा | certificate + kadaisi thethi/thedhi, last date, admission, exam |
| U21 | eviction notice, demolish, encroachment, land grabbed | ஆக்கிரமிப்பு, வெளியேற்ற, இடிக்க | कब्ज़ा, बेदखली, घर तोड़ने का नोटिस | aakramippu/akramippu, veetai idikka, kaali panna sollranga |

## 5. Modifiers (they raise, never lower)
**M1 Duration.** Fires when the petition says the problem has lasted **2 days or more** (ASSUMPTION: the 2-day line). It raises **Normal → High**, and only when the problem is an essential service: water_supply, electricity or sanitation. Reason: `Essential service out for days: getting worse`. It does not fire for roads, health, police or revenue, because "pothole for 6 months" is old but not getting worse (ASSUMPTION). Hours ("since morning") do not count.
- en: for 3 days, since 3 days, 3 days now, for a week, since last week, for many days
- ta: 3 நாட்களாக, மூன்று நாட்களாக, இரண்டு நாட்களாக, ஒரு வாரமாக, பல நாட்களாக
- hi: 3 दिन से, तीन दिन से, दो दिन से, एक हफ्ते से, कई दिनों से
- tanglish: 3 naal ah/aa, rendu naala, moonu naala, naalu naala, oru vaaram ah/aa, 3 days ah

**M2 Vulnerable person.** Fires on a child, an elderly person, a pregnant woman, a disabled person, a patient, or a school or hospital nearby. It raises **Normal → High** only. It never makes Critical by itself: Critical comes only from U1–U9, so a clerk can always see which danger caused it. If a High or Critical rule also fired, the level stays and the reason gets ` (vulnerable person affected)` added. ASSUMPTION: this whole design; M2 will be the noisiest rule ("please build a school wall" fires it), so the error analysis must count its false alarms.
- en: child, children, kids, baby, school, elderly, old man/woman, pregnant, disabled, patient, hospital
- ta: குழந்தை, குழந்தைகள், பள்ளி, முதியவர், வயதானவர், கர்ப்பிணி, மாற்றுத்திறனாளி, நோயாளி, மருத்துவமனை
- hi: बच्चा, बच्चे, स्कूल, बुज़ुर्ग, गर्भवती, विकलांग, दिव्यांग, मरीज़, अस्पताल
- tanglish: kozhandhai/kulanthai/kuzhandhai, pasanga, paiyan/ponnu (son/daughter; ASSUMPTION: may also mean an adult child), school, vayasaanavanga/vayasaana, paati/thatha, pregnant/karbini, maatru thiranali, patient, hospital/aaspathri

## 6. What stays Normal (per department, for the generator and test writers)
- water_supply: low pressure once, new connection request, water bill correction.
- roads: small potholes, resurfacing request, speed breaker request, road name board.
- electricity: wrong bill, meter shift request, one street light out (no "dark/unsafe" cue).
- sanitation: new dustbin request, garbage collected late once, drain cleaning before monsoon.
- health: mosquito spraying request, stray dogs roaming (no bite), PHC timing question.
- police: noise from a function, wrong parking, request for a night patrol.
- revenue: patta name change, certificate delayed with no deadline, ration card correction.

## 7. False alarms and negation: what keyword rules cannot do
Keyword rules match words, not meaning. These will fire wrongly, and that is accepted under D4 (a false alarm is cheaper than a missed emergency):
- Already fixed: "the wire was fixed yesterday", "கம்பி சரி செய்யப்பட்டது", "तार ठीक हो गया", "kambi sari pannitanga". U1 still fires.
- Past or hypothetical: "last year there was a fire here", "a child may fall someday". U2 and M2 fire.
- Other meanings: "I was shocked by my bill" (U1 on "shock"); "heart attack" also matches "attack" in U6 (U4 must be checked first so the reason is medical); "current" in Tanglish usually means electricity but can mean "now".
- Tamil joins words together, so a short stem matches inside other words: தீ ("fire") sits inside தீர்வு ("solution"). Use the longer forms listed (தீப்பிடித்து, தீ விபத்து), never a bare தீ.
- Negated service: "water is coming now, only low pressure" contains "water" and could match careless U10 patterns; match the full phrase "water not coming", not single words.
**Honest statement:** keyword rules cannot handle negation, tense or sarcasm. The model is meant to handle these, but the rules can only raise, so a rule false alarm always shows in the output. The error analysis (`docs/EVAL.md`, 10 failure cases) must check rule-raised false alarms on purpose and report how many there were.

## 8. Guide examples (24: 3 levels × 4 styles × 2). NOT test data.
| # | Style | Level | Example petition | Dept | Fires |
|---|---|---|---|---|---|
| 1 | en | Critical | A live electric wire has fallen on the road near the school gate on 3rd Cross Street. | electricity | U1 (+M2) |
| 2 | en | Critical | Drain water is mixing with our drinking water tap; it smells and two children are vomiting. | water_supply | U3 (+M2) |
| 3 | en | High | No drinking water in our street for 4 days; we are buying cans. | water_supply | U10 (+M1) |
| 4 | en | High | Chain snatching has happened three times this month near the bus stop. | police | U19 |
| 5 | en | Normal | The road in front of our house has small potholes; please resurface it. | roads | none |
| 6 | en | Normal | My patta still shows the old owner's name; please update it. | revenue | none |
| 7 | ta | Critical | எங்கள் தெருவில் மின்கம்பி அறுந்து கீழே கிடக்கிறது, மின்சாரம் பாய்கிறது. | electricity | U1 |
| 8 | ta | Critical | தெருவில் மூடி இல்லாத மேன்ஹோல் உள்ளது, நேற்று இரவு ஒருவர் விழுந்தார். | sanitation | U7 |
| 9 | ta | High | மூன்று நாட்களாக எங்கள் பகுதியில் கரண்ட் இல்லை. | electricity | U12 (+M1) |
| 10 | ta | High | சாக்கடை நிரம்பி வழிகிறது, கழிவுநீர் சாலையில் தேங்கி நிற்கிறது. | sanitation | U15 |
| 11 | ta | Normal | எங்கள் தெருவில் புதிய குப்பைத் தொட்டி வைக்க வேண்டும். | sanitation | none |
| 12 | ta | Normal | பேருந்து நிறுத்தம் அருகே வாகனங்கள் தவறாக நிறுத்தப்படுகின்றன. | police | none |
| 13 | hi | Critical | हमारी गली में ट्रांसफार्मर से चिंगारी निकल रही है और आग लग गई है। | electricity | U2 |
| 14 | hi | Critical | मोहल्ले में कई लोगों को उल्टी और दस्त हो रहे हैं। | health | U5 |
| 15 | hi | High | मुख्य सड़क धंस गई है, कल रात एक बाइक गिर गई। | roads | U13 |
| 16 | hi | High | प्राथमिक स्वास्थ्य केंद्र में दो दिन से डॉक्टर नहीं हैं। | health | U18 (M1 not, health) |
| 17 | hi | Normal | मेरे बिजली के बिल में गलत राशि आई है, कृपया जाँच करें। | electricity | none |
| 18 | hi | Normal | हमारे इलाके में मच्छर बहुत हैं, कृपया दवा का छिड़काव करें। | health | none |
| 19 | tanglish | Critical | Engal theruvula current kambi arunthu road la kedakku, pasanga vilayadra idam. | electricity | U1 (+M2) |
| 20 | tanglish | Critical | Veetukkulla vellam vandhuduchu, vayasaana amma maatikittanga. | revenue | U9 (+M2) |
| 21 | tanglish | High | Naalu naala thanni varala, lorry um varala. | water_supply | U10 (+M1) |
| 22 | tanglish | High | Theru naai en paiyana kadichiduchu, innum niraya naai suthudhu. | health | U16 |
| 23 | tanglish | Normal | Puthu water connection ku apply pannirukken, status sollunga. | water_supply | none |
| 24 | tanglish | Normal | Community certificate ku apply panni rendu maasam aachu. | revenue | none (M1 not, revenue; U20 not, no deadline) |

Street names are generic placeholders; no real people, numbers or addresses appear here.
Note on #22: "en paiyan" (my son) is a child cue that the M2 list above misses; test writers will use words like this, so the error analysis should watch for it.

## 9. Open
- `TODO(verify): native speaker to check` every ta / hi / tanglish keyword (section 4, 5) and examples 7–24. Tick here when done: ta ☐ · hi ☐ · tanglish ☐.
- Planner confirmed (D16, 17 Dec): the no-rule reason wording, the 2-day M1 line and its 3 departments, M2 never making Critical. Flood under revenue stays, but its source is still `TODO(verify)`.
- If Telugu is claimed (D10), add a `te` column to section 4 and two examples per level, checked by a Telugu speaker.
