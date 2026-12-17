"""The complaint templates.

PROBLEMS[(department, level)] is a list of 2 problems. Each problem has 2 phrasings in each
of the 4 styles, so there are 4 templates per department x level x style. Two phrasings of
the same problem are what a planted duplicate pair uses (same complaint, reworded).

Slots: {st} street, {lm} landmark phrase, {n} number of days (all filled from slots.py).
Critical and High phrasings contain the trigger words of the matching rule in docs/URGENCY.md.
Normal phrasings follow URGENCY.md section 6 and avoid every Critical/High/M1/M2 trigger.
TODO(verify): native speaker to check every ta / hi / tanglish string.
"""


def P(en, ta, hi, tanglish):
    return {"en": en, "ta": ta, "hi": hi, "tanglish": tanglish}


PROBLEMS = {
    # ------------------------------------------------------------------ electricity
    ("electricity", "Critical"): [
        # U1 live wire
        P(["A live wire has fallen on the road in {st}, {lm}.",
           "Electric wire fallen across {st}; people are walking under it, please send the lineman at once."],
          ["{st} பகுதியில் {lm} மின்கம்பி அறுந்து கீழே கிடக்கிறது, மின்சாரம் பாய்கிறது.",
           "மின் கம்பி அறுந்து தொங்குகிறது, ஷாக் அடிக்கும் அபாயம் உள்ளது. இடம்: {st} பகுதி, {lm}."],
          ["{st} में {lm} बिजली का तार गिरा हुआ है और उसमें करंट है।",
           "नंगा तार सड़क पर लटक रहा है, {st} में कभी भी हादसा हो सकता है।"],
          ["{st} la {lm} current kambi arunthu road la kedakku, shock adikuthu.",
           "Karent kambi arundhu thongudhu {st} la, yaaravathu thottaa aapathu."]),
        # U2 fire / transformer
        P(["The transformer burst with a loud sound on {st} and there is fire and sparks coming from it.",
           "Sparks and smoke are coming from the transformer {lm}; a fire may start any moment."],
          ["{st} பகுதியில் டிரான்ஸ்பார்மர் வெடித்து தீப்பொறி பறக்கிறது.",
           "{lm} உள்ள மின்கம்பத்தில் தீப்பிடித்து புகை வருகிறது, உடனே வாருங்கள்."],
          ["{st} में ट्रांसफार्मर फटा और चिंगारी निकल रही है।",
           "{lm} बिजली के खंभे पर आग लग गई है और धुआं निकल रहा है।"],
          ["{st} la transformer vedichu spark varuthu, romba bayama irukku.",
           "{lm} meter la thee pidichu pugai varuthu, seekkiram paarunga."]),
    ],
    ("electricity", "High"): [
        # U12 power cut
        P(["There has been a power cut in {st} since morning and no electricity in any house.",
           "No current in our area {lm}; the power cut is happening again and again, please restore supply."],
          ["{st} பகுதியில் காலையிலிருந்து மின்சாரம் இல்லை, மின்வெட்டு தொடர்கிறது.",
           "எங்கள் பகுதியில் {lm} கரண்ட் இல்லை, எல்லா வீடுகளிலும் இருட்டு."],
          ["{st} में सुबह से बिजली नहीं है, पूरे इलाके में बिजली कटौती हो रही है।",
           "हमारे मोहल्ले {lm} लाइट नहीं है, कृपया जल्दी बिजली चालू करें।"],
          ["{st} la morning la irundhu current illa, power cut aagudhu.",
           "Engal area {lm} current poyiduchu, innum varala, seekkiram sari pannunga."]),
        # U14 street lights + dark
        P(["Street lights are not working on the whole street in {st}; it is dark and unsafe at night.",
           "The street lights are not working {lm} and it is very dark; women are afraid to walk."],
          ["{st} பகுதி முழுவதும் தெருவிளக்கு எரியவில்லை, இரவில் இருட்டாக உள்ளது.",
           "{lm} தெருவிளக்குகள் எரியவில்லை, இருட்டில் நடக்கவே பயமாக இருக்கிறது."],
          ["{st} की पूरी गली में स्ट्रीट लाइट बंद है, रात में अंधेरा रहता है।",
           "{lm} स्ट्रीट लाइट बंद हैं और बहुत अंधेरा है, रात को चलना असुरक्षित है।"],
          ["{st} full ah street light eriyala, night la romba iruttu.",
           "{lm} theru vilakku eriyalai, irutta irukku, nadakka bayama irukku."]),
    ],
    ("electricity", "Normal"): [
        # wrong bill
        P(["My electricity bill this month shows a wrong amount, please check and correct it.",
           "The bill I received has a reading much higher than my usage; kindly verify the meter reading."],
          ["இந்த மாத மின் கட்டணம் தவறாக வந்துள்ளது, சரிபார்த்து திருத்தவும்.",
           "மின் மீட்டர் அளவீடு தவறாக பதிவாகியுள்ளது, கட்டணத்தை சரிசெய்ய வேண்டும்."],
          ["मेरे बिजली के बिल में गलत राशि आई है, कृपया जाँच करें।",
           "इस महीने का बिल मेरे उपयोग से बहुत ज़्यादा है, मीटर रीडिंग दोबारा देखें।"],
          ["Intha maasam current bill thappa vandhirukku, konjam check pannunga.",
           "EB bill la reading thappa potturukkanga, correct pannunga please."]),
        # meter shift / one street light
        P(["Please shift the electric meter at our house in {st} to the outside wall.",
           "One street light {lm} is not working; please replace the bulb."],
          ["எங்கள் வீட்டின் மின் மீட்டரை வெளிப்புறச் சுவருக்கு மாற்றித் தர வேண்டும்.",
           "{lm} ஒரு தெருவிளக்கு எரியவில்லை, பல்பை மாற்றவும்."],
          ["कृपया हमारे घर का बिजली मीटर बाहर की दीवार पर शिफ्ट कर दें।",
           "{lm} एक स्ट्रीट लाइट खराब है, कृपया बल्ब बदलवा दें।"],
          ["Engal veetu meter ah veliya shift pannanum, apply pannirukken.",
           "{lm} oru street light mattum eriyala, bulb maathunga."]),
    ],
    # ------------------------------------------------------------------ sanitation
    ("sanitation", "Critical"): [
        # U7 open manhole
        P(["There is an open manhole without a lid on {st} {lm}; someone can fall in at night.",
           "The manhole without lid in front of the shops {lm} is still uncovered, a cow already slipped in."],
          ["{st} பகுதியில் மூடி இல்லாத மேன்ஹோல் உள்ளது, இரவில் யாராவது விழுந்துவிடுவார்கள்.",
           "{lm} திறந்த சாக்கடை குழி மூடப்படாமல் உள்ளது, குழந்தைகள் விழும் ஆபத்து."],
          ["{st} में खुला मैनहोल है, ढक्कन नहीं है, रात में कोई गिर सकता है।",
           "{lm} सड़क पर खुला गड्ढा है, कृपया तुरंत ढकवाएं।"],
          ["{st} la manhole moodi illa, night la yaaravathu vilunthuduvaanga.",
           "{lm} open saakkadai kuzhi moodaama irukku, romba aapathu."]),
        # U3 sewage in water
        P(["Drain water mixing with our drinking water pipe on {st}; we are getting dirty smelly tap water.",
           "Sewage in drinking water: the tap water is full of worms in water and smells of the drain."],
          ["குடிநீரில் கழிவுநீர் கலந்து வருகிறது, {st} பகுதியில் குழாய் தண்ணீரில் நாற்றம் அடிக்கிறது.",
           "{lm} சாக்கடை நீர் கலக்கிறது குடிநீர் குழாயில், தண்ணீரில் புழு வருகிறது."],
          ["{st} में पीने के पानी में नाली का पानी मिल रहा है, नल से बदबूदार पानी आ रहा है।",
           "{lm} नल के पानी में कीड़े आ रहे हैं और गंदा पानी मिल रहा है।"],
          ["{st} la kudineer la saakkadai thanni kalandhu varudhu, tap thanni naaruthu.",
           "{lm} kalivu neer kalanthu kudineer la pulu varudhu."]),
    ],
    ("sanitation", "High"): [
        # U15 overflow
        P(["The drain is overflowing on {st} and sewage is standing on the road.",
           "Blocked drain {lm} has overflowed, dirty water is flowing on the road and entering the shops."],
          ["{st} பகுதியில் சாக்கடை நிரம்பி வழிகிறது, கழிவுநீர் தேங்கி நிற்கிறது.",
           "{lm} சாக்கடை நிரம்பி வழிகிறது, கழிவுநீர் சாலையில் ஓடுகிறது."],
          ["{st} में नाली ओवरफ्लो हो रही है और नाली का पानी सड़क पर भर गया है।",
           "{lm} नाली का पानी सड़क पर बह रहा है, बहुत बदबू है।"],
          ["{st} la saakkadai overflow aagi thanni road la nikkudhu.",
           "{lm} drainage block aagi saakkadai thanni road la odudhu."]),
        # M1 garbage for days
        P(["Garbage has not been collected on {st} for {n} days and the heap is rotting; rats and flies everywhere.",
           "Garbage not collected since {n} days; the pile near the dustbin {lm} is growing and spilling onto the road."],
          ["{st} பகுதியில் {n} நாட்களாக குப்பை எடுக்கப்படவில்லை, குப்பை அழுகி நாற்றம் வீசுகிறது.",
           "{lm} குப்பைத் தொட்டி நிரம்பி {n} நாட்களாக யாரும் அள்ளவில்லை."],
          ["{st} में {n} दिन से कचरा नहीं उठाया गया है, कचरा सड़ रहा है।",
           "{lm} कचरे का ढेर {n} दिन से पड़ा है, मक्खियां और बदबू फैल रही है।"],
          ["{st} la {n} naala kuppai edukkala, kuppai alugi naaruthu.",
           "{lm} kuppai thotti nirambi {n} days ah yaarum edukkala."]),
    ],
    ("sanitation", "Normal"): [
        # new dustbin
        P(["Please place a new dustbin on {st} {lm}; people throw waste on the roadside.",
           "Request to install a garbage bin near our house in {st}, as there is none nearby."],
          ["{st} பகுதியில் புதிய குப்பைத் தொட்டி வைக்க வேண்டும்.",
           "{lm} ஒரு குப்பைத் தொட்டி இல்லை, வைத்துத் தர வேண்டுகிறேன்."],
          ["{st} में एक नया कूड़ेदान लगवाने की कृपा करें।",
           "{lm} कोई कूड़ेदान नहीं है, कृपया एक डस्टबिन रखवा दें।"],
          ["{st} la oru puthu dustbin vaikkanum, request pannikaren.",
           "{lm} kuppai thotti illa, oru dustbin vechchu thaanga."]),
        # late once / drain cleaning
        P(["The garbage truck came late today in {st}; please make the timing regular.",
           "Please clean the drains on {st} before the monsoon so that water flows properly."],
          ["இன்று {st} பகுதியில் குப்பை வண்டி தாமதமாக வந்தது, நேரத்தை சீராக்கவும்.",
           "மழைக்காலத்துக்கு முன் {st} பகுதி சாக்கடையைத் தூர்வார வேண்டும்."],
          ["आज {st} में कचरा गाड़ी देर से आई, कृपया समय ठीक करें।",
           "बारिश से पहले {st} की नालियों की सफाई करवा दीजिए।"],
          ["Innaikku {st} la kuppai vandi late ah vandhuchu, time correct ah vara sollunga.",
           "Mazhai kaalathukku munnadi {st} la saakkadai clean pannunga."]),
    ],
    # ------------------------------------------------------------------ water_supply
    ("water_supply", "Critical"): [
        # U3 sewage in tap water
        P(["Drain water mixing with the drinking water supply at {st}; the tap water is yellow and smells badly.",
           "We are getting dirty smelly tap water {lm}, sewage in drinking water for sure, and people have started feeling sick."],
          ["குடிநீரில் கழிவுநீர் கலந்து வருகிறது, {st} பகுதியில் குழாயில் வரும் தண்ணீர் மஞ்சளாக உள்ளது.",
           "{lm} குழாய் தண்ணீரில் நாற்றம் அடிக்கிறது, சாக்கடை நீர் கலக்கிறது, குடிக்கவே முடியவில்லை."],
          ["{st} में पीने के पानी में नाली का पानी मिल रहा है, पानी पीला है।",
           "{lm} नल में बदबूदार पानी आ रहा है और कीड़े भी निकल रहे हैं।"],
          ["{st} la kudineer la saakkadai thanni kalandhu varudhu, thanni manjal ah irukku.",
           "{lm} tap la thanni naaruthu, pulu vera varudhu, kudikka mudiyala."]),
        # U3 broken pipe beside drain
        P(["The drinking water pipeline on {st} has cracked beside the drain and drain water is mixing into it.",
           "Dirty smelly tap water has been coming since morning and there are worms in water; please test and clean the line."],
          ["குடிநீர் குழாய் சாக்கடை அருகே உடைந்து கழிவுநீர் கலந்து வருகிறது, {st} பகுதி.",
           "குழாய் தண்ணீரில் புழு வருகிறது, நாற்றமும் அடிக்கிறது, {lm}."],
          ["{st} में पीने के पानी की पाइप नाली के पास टूट गई है, नाली का पानी मिल रहा है।",
           "नल के पानी में कीड़े और बदबू है, {lm} गंदा पानी मिल रहा है।"],
          ["{st} la kudineer pipe saakkadai pakkathula udanju kalivu neer kalanthu varudhu.",
           "Tap thanni la pulu irukku, thanni naaruthu, {lm} yaarum kudikka mudiyala."]),
    ],
    ("water_supply", "High"): [
        # U10 no water
        P(["There is no water in our street {st}; the tanker did not come and we have no drinking water.",
           "Water not coming in the tap {lm} for {n} days; we are buying cans."],
          ["{st} பகுதியில் தண்ணீர் வரவில்லை, லாரி வரவில்லை, குடிநீர் இல்லை.",
           "{n} நாட்களாக {lm} குழாயில் தண்ணீர் வரவில்லை, கேன் தண்ணீர் வாங்குகிறோம்."],
          ["{st} में पानी नहीं आ रहा है, टैंकर नहीं आया।",
           "{n} दिन से {lm} पानी की सप्लाई बंद है, पीने का पानी नहीं है।"],
          ["{st} la thanni varala, lorry um varala.",
           "{n} days ah {lm} kudineer illa, can thanni vaanguvom."]),
        # U11 pipe burst
        P(["A water pipe burst on {st} and clean water has been wasting on the road for hours.",
           "The main pipeline leak {lm} is getting bigger; there is water wasting on road all day."],
          ["{st} பகுதியில் குழாய் உடைந்து தண்ணீர் வீணாக சாலையில் ஓடுகிறது.",
           "{lm} குழாய் உடைந்து பெரிய அளவில் தண்ணீர் வீணாக போகிறது."],
          ["{st} में पाइप फट गया है और पानी बर्बाद हो रहा है।",
           "{lm} मुख्य पाइपलाइन लीक हो रही है, पानी सड़क पर बह रहा है।"],
          ["{st} la pipe odanju thanni veena poguthu.",
           "{lm} main pipe odanju roadu la thanni odudhu, thanni veena poguthu."]),
    ],
    ("water_supply", "Normal"): [
        # low pressure once
        P(["The water pressure in our tap is low this morning on {st}; please check the valve.",
           "Water is coming but with very low pressure today; kindly look into it."],
          ["இன்று காலை {st} பகுதியில் குழாயில் தண்ணீர் அழுத்தம் குறைவாக வருகிறது, சரிபார்க்கவும்.",
           "தண்ணீர் வருகிறது ஆனால் இன்று அழுத்தம் மிகக் குறைவு, பார்க்கவும்."],
          ["आज सुबह {st} में नल में पानी का दबाव कम है, कृपया वाल्व देख लें।",
           "पानी आ रहा है लेकिन आज दबाव बहुत कम है, कृपया जाँच करें।"],
          ["Innaikku morning {st} la tap la pressure romba kammiya irukku, paarunga.",
           "Thanni varudhu aana innaikku pressure kammi, konjam check pannunga."]),
        # new connection / bill
        P(["I have applied for a new water connection at my house in {st}; please tell me the status.",
           "My water bill for this month has a wrong amount; please correct it."],
          ["{st} பகுதியில் உள்ள என் வீட்டுக்கு புதிய குடிநீர் இணைப்பு கேட்டு விண்ணப்பித்துள்ளேன், நிலையை தெரிவிக்கவும்.",
           "இந்த மாத தண்ணீர் வரி தவறாக வந்துள்ளது, திருத்தித் தரவும்."],
          ["मैंने {st} में अपने घर के लिए नया पानी कनेक्शन मांगा है, कृपया स्थिति बताएं।",
           "इस महीने का पानी का बिल गलत आया है, कृपया ठीक करें।"],
          ["{st} la en veetuku puthu water connection ku apply pannirukken, status sollunga.",
           "Intha maasam water bill thappa vandhirukku, correct pannunga."]),
    ],
    # ------------------------------------------------------------------ roads
    ("roads", "Critical"): [
        # U7 open pit / manhole
        P(["A deep open pit has been left uncovered on {st} {lm} after digging work; an open pit on the road can cause a serious fall.",
           "The open manhole on the road {lm} has no cover and two-wheelers can fall in at night."],
          ["{st} பகுதியில் தோண்டிய குழி மூடப்படாமல் உள்ளது, இரவில் வாகனங்கள் விழும் ஆபத்து.",
           "{lm} சாலையில் மூடி இல்லாத மேன்ஹோல் உள்ளது, பெரிய விபத்து நடக்கலாம்."],
          ["{st} में खुदाई के बाद खुला गड्ढा छोड़ दिया गया है, रात में कोई भी गिर सकता है।",
           "{lm} सड़क पर खुला मैनहोल है, ढक्कन नहीं है।"],
          ["{st} la thondina kuzhi moodaama irukku, night la vandi vilunthuduvaanga.",
           "{lm} road la manhole moodi illama irukku, periya accident aagum."]),
        # U8 tree / wall about to fall
        P(["A big tree about to fall on the road in {st}; it is leaning over the houses.",
           "Wall about to fall: the old compound wall {lm} is cracked and leaning on the road."],
          ["{st} பகுதியில் பெரிய மரம் சாய்ந்து விழும் நிலையில் உள்ளது.",
           "{lm} பழைய சுவர் இடிந்து சாலையில் விழும் நிலையில் உள்ளது."],
          ["{st} में एक बड़ा पेड़ गिरने वाला है, सड़क की तरफ झुका हुआ है।",
           "{lm} पुरानी दीवार गिरने वाली है, दरारें पड़ गई हैं।"],
          ["{st} la periya maram saanju vizhura nilamai la irukku.",
           "{lm} pazhaya suvar idinju vizhura nilamai la irukku, road pakkam saanjirukku."]),
    ],
    ("roads", "High"): [
        # U13 caved in
        P(["The road has caved in on {st} {lm} and a big pothole has formed; accidents are happening.",
           "A deep pothole in the middle of the road on {st}; two bikes slipped here this week."],
          ["{st} பகுதியில் சாலை உள்வாங்கி பெரிய பள்ளம் ஏற்பட்டுள்ளது, விபத்து நடக்கிறது.",
           "{lm} சாலையில் பெரிய பள்ளம் உள்ளது, இந்த வாரம் இரண்டு பேர் கீழே விழுந்தார்கள்."],
          ["{st} में सड़क धंस गई है, बड़ा गड्ढा बन गया है और हादसे हो रहे हैं।",
           "{lm} सड़क पर बड़ा गड्ढा है, कल एक बाइक गिर गई।"],
          ["{st} la road ulvaangi periya pallam vizhundhuruku, accident aaguthu.",
           "{lm} road la periya pallam, bike vilundhuchu, paathukkonga."]),
        # U13 sinkhole
        P(["A sinkhole has appeared on {st} after the rain and vehicles are getting stuck; an accident is waiting to happen.",
           "The road surface near the culvert {lm} has collapsed; there is a big pothole and a few accidents already."],
          ["மழைக்குப் பிறகு {st} பகுதியில் சாலை உள்வாங்கி வாகனங்கள் சிக்குகின்றன.",
           "{lm} பாலத்தருகே சாலை சரிந்து பெரிய பள்ளம் விழுந்துள்ளது, விபத்து அபாயம்."],
          ["बारिश के बाद {st} में सड़क धंस गई है और गाड़ियां फंस रही हैं, दुर्घटना हो सकती है।",
           "{lm} पुलिया के पास सड़क टूटकर बड़ा गड्ढा हो गया है, हादसा हो चुका है।"],
          ["Mazhai ku aprom {st} la road ulvangiduchu, vandi maatikkuthu, accident aagum.",
           "{lm} paalam pakkathula periya pallam, accident aaguthu."]),
    ],
    ("roads", "Normal"): [
        # resurface
        P(["The road in front of our house in {st} has small potholes; please resurface it.",
           "Kindly relay the road on {st}, as the top layer has worn out over time."],
          ["{st} பகுதியில் சாலையில் சிறிய பள்ளங்கள் உள்ளன, புதிய சாலை போட வேண்டும்.",
           "{st} சாலையின் மேல் பகுதி தேய்ந்துவிட்டது, மறுசீரமைக்கக் கோருகிறேன்."],
          ["{st} में सड़क पर छोटे गड्ढे हैं, कृपया दोबारा सड़क बनवाएं।",
           "{st} की सड़क की ऊपरी परत घिस गई है, मरम्मत करवा दीजिए।"],
          ["{st} la road la sinna pallam irukku, puthusa road podunga.",
           "{st} road mela layer thaenju poyiduchu, resurface pannunga."]),
        # speed breaker / name board
        P(["Please construct a speed breaker {lm} on {st} as vehicles pass fast.",
           "The road name board at {st} is missing; please install a new one."],
          ["{lm} வேகத்தடை அமைக்க வேண்டும், வாகனங்கள் வேகமாக செல்கின்றன.",
           "{st} பெயர்ப் பலகை இல்லை, புதிய பெயர்ப் பலகை வைக்கவும்."],
          ["{lm} स्पीड ब्रेकर बनवाइए, गाड़ियां तेज़ चलती हैं।",
           "{st} का नाम बोर्ड गायब है, नया बोर्ड लगवाएं।"],
          ["{lm} oru speed breaker poodunga, vandi romba vegama poguthu.",
           "{st} la road name board illa, puthu board vaikkanum."]),
    ],
    # ------------------------------------------------------------------ health
    ("health", "Critical"): [
        # U4 medical emergency
        P(["A man is unconscious on the road {lm} after chest pain, and the ambulance not came even after calling.",
           "An old person fainted at {st} and is bleeding from the head; please send an ambulance now."],
          ["{st} பகுதியில் ஒருவர் மயக்கம் அடைந்து விழுந்துவிட்டார், நெஞ்சு வலி உள்ளது, ஆம்புலன்ஸ் வரவில்லை.",
           "{lm} ஒருவருக்கு பாம்பு கடித்து விட்டது, ரத்தம் வருகிறது, உடனே உதவி தேவை."],
          ["{st} में एक आदमी बेहोश पड़ा है, सीने में दर्द है, एम्बुलेंस नहीं आई।",
           "{lm} एक व्यक्ति को सांप ने काटा है और खून बह रहा है, तुरंत मदद भेजें।"],
          ["{st} la oruthar mayakkam pottu vizhundhutaru, nenju vali irukku, ambulance varala.",
           "{lm} oruthara paambu kadichu, ratham varudhu, seekkiram udhavi venum."]),
        # U5 many people ill
        P(["Many people in {st} have vomiting and diarrhoea since last night; every house has someone sick.",
           "Fever and loose motion in the whole street {lm}; many people are sick and it may be cholera."],
          ["{st} பகுதியில் பலருக்கு வாந்தி, வயிற்றுப்போக்கு உள்ளது, எல்லா வீட்டிலும் ஒருவர் நோயாளி.",
           "{lm} பலருக்கு காய்ச்சல் மற்றும் வாந்தி, டெங்கு பரவுகிறதோ என்று பயமாக உள்ளது."],
          ["{st} में कई लोगों को उल्टी और दस्त हो रहे हैं, हर घर में कोई बीमार है।",
           "{lm} कई लोगों को तेज़ बुखार है और हैजा का शक है।"],
          ["{st} la niraya per ku vaanthi, loose motion, ella veetlayum yaaravathu sick.",
           "{lm} ellarukkum kaaichal, dengue paravudhonnu bayama irukku."]),
    ],
    ("health", "High"): [
        # U16 dog bite
        P(["A stray dog attacked a boy on {st} and the dog bite needs an anti-rabies injection; many dogs roam here.",
           "My neighbour got a dog bite {lm}; the dog bit two people today."],
          ["{st} பகுதியில் தெருநாய் ஒருவரை கடித்துவிட்டது, நாய் கடித்து ஊசி போட வேண்டும்.",
           "{lm} தெருநாய் இரண்டு பேரை கடித்தது, நாய் கடித்து காயம் ஏற்பட்டது."],
          ["{st} में आवारा कुत्ते ने एक बच्चे को काट लिया, कुत्ते ने काटा है, इंजेक्शन चाहिए।",
           "{lm} आवारा कुत्ते लोगों को काट रहे हैं, आज दो लोगों को कुत्ते ने काटा।"],
          ["{st} la theru naai oruthara kadichiduchu, naai kadichu injection poadanum.",
           "{lm} theru naai rendu perai kadichiduchu, naai kadichu kaayam."]),
        # U18 no doctor
        P(["There is no doctor at the primary health centre {lm} since morning and no medicine for patients.",
           "The PHC closed today and people from {st} are being turned away; there is no doctor available."],
          ["{lm} சுகாதார நிலையத்தில் மருத்துவர் இல்லை, மருந்து இல்லை என்று திருப்பி அனுப்புகிறார்கள்.",
           "{st} பகுதி சுகாதார நிலையம் மூடி இருக்கிறது, சிகிச்சைக்கு யாரும் இல்லை."],
          ["{lm} स्वास्थ्य केंद्र में डॉक्टर नहीं हैं और दवा नहीं है, मरीज़ वापस लौट रहे हैं।",
           "{st} का स्वास्थ्य केंद्र बंद है, इलाज के लिए कोई नहीं है।"],
          ["{lm} PHC la doctor illa, marunthu illa, patients ah thirumba anupraanga.",
           "{st} PHC moodiruku, treatment ku yaarum illa."]),
    ],
    ("health", "Normal"): [
        # mosquito spraying
        P(["There are many mosquitoes on {st}; please arrange fogging in the area.",
           "Kindly spray mosquito medicine in the drains on {st}."],
          ["{st} பகுதியில் கொசுத் தொல்லை அதிகம், புகை மருந்து அடிக்க வேண்டும்.",
           "கொசு மருந்து தெளிக்க வேண்டுகிறேன், {lm}."],
          ["{st} में मच्छर बहुत हैं, कृपया दवा का छिड़काव करवाएं।",
           "{lm} मच्छरों के लिए फॉगिंग करवा दीजिए।"],
          ["{st} la kosu thollai jaasthi, fogging pannunga.",
           "{lm} kosu marundhu adikka sollunga."]),
        # PHC timing / dogs roaming, no bite
        P(["Please tell us the timings of the primary health centre in {st}; the board is not clear.",
           "Several stray dogs roam freely {lm}; kindly take them away to the shelter."],
          ["{st} சுகாதார நிலையத்தின் நேரம் என்ன என்று பலகையில் தெளிவாக இல்லை, தெரிவிக்கவும்.",
           "{lm} நாய்கள் அதிகமாக சுற்றித் திரிகின்றன, பிடித்துச் செல்ல வேண்டும்."],
          ["{st} के स्वास्थ्य केंद्र का समय क्या है, बोर्ड पर साफ़ नहीं लिखा है।",
           "{lm} बहुत सारे कुत्ते घूमते रहते हैं, कृपया उन्हें पकड़वाएं।"],
          ["{st} PHC timing enna nu board la clear ah illa, sollunga.",
           "{lm} naai niraya suthikitte irukku, pidichu kondu ponga."]),
    ],
    # ------------------------------------------------------------------ police
    ("police", "Critical"): [
        # U6 violence
        P(["A group attacked a man with a knife on {st} {lm}; please send the police immediately.",
           "A neighbour is threatening to kill my family and beating my brother; we are scared."],
          ["{st} பகுதியில் சிலர் கத்தியுடன் ஒருவரை தாக்கினார்கள், உடனே போலீஸ் வர வேண்டும்.",
           "ஒருவர் எங்களுக்கு கொலை மிரட்டல் விடுக்கிறார், {lm} அடித்து தகராறு செய்கிறார்."],
          ["{st} में कुछ लोगों ने चाकू से एक व्यक्ति पर हमला किया और मारपीट की, पुलिस भेजिए।",
           "पड़ोसी जान से मारने की धमकी दे रहा है, {lm} मारपीट हुई है।"],
          ["{st} la sila peru kathi vechu oruthara adichitanga, police seekkiram vaanga.",
           "Oruthar kolai mirattal vidraar, {lm} adichu thagaraaru panraar."]),
        # U6 missing child
        P(["A child missing from {st} since this evening; we fear the child was kidnapped.",
           "A girl was kidnapped from the road {lm}; a van left in a hurry."],
          ["{st} பகுதியில் இருந்து மாலை முதல் குழந்தை காணவில்லை, கடத்தியிருக்கலாம் என்று பயம்.",
           "{lm} குழந்தை காணவில்லை, ஒரு வேனில் கடத்திச் சென்றதாக தெரிகிறது."],
          ["{st} से शाम से बच्चा लापता है, अपहरण का शक है।",
           "{lm} से एक बच्ची का अपहरण हो गया, बच्चा लापता है, कृपया तुरंत कार्रवाई करें।"],
          ["{st} la irundhu kozhandhai kaanom, evening la irundhu theduraom.",
           "{lm} kulanthai kaanavillai, yaaro kidnap panni irukkalaam."]),
    ],
    ("police", "High"): [
        # U19 chain snatching / theft
        P(["Chain snatching has happened three times this month near {lm} on {st}.",
           "Theft in houses on {st} is happening again and again; there were two thefts last week."],
          ["{st} பகுதியில் இந்த மாதம் மூன்று முறை செயின் பறிப்பு நடந்துள்ளது.",
           "{lm} தொடர்ந்து திருட்டு நடக்கிறது, இரவு ரோந்து தேவை."],
          ["{st} में इस महीने तीन बार चेन छीनने की घटना हुई है।",
           "{lm} बार-बार चोरी हो रही है, पुलिस गश्त बढ़ाएं।"],
          ["{st} la intha maasam moonu thadava chain parippu nadandhuruku.",
           "{lm} thiruttu thodarndhu nadakkuthu, night patrol venum."]),
        # U19 harassment / drunk
        P(["Drunkards gather every night {lm} and harass women passing on {st}.",
           "Eve teasing by a group of boys near {lm} happens daily; girls are afraid."],
          ["{lm} குடிகாரர்கள் தொல்லை தினமும் இரவில் அதிகம், பெண்கள் செல்ல முடியவில்லை.",
           "{st} பகுதியில் பெண்களை கேலி செய்வது தினமும் நடக்கிறது."],
          ["{lm} रोज़ रात शराबी जमा होते हैं और महिलाओं से छेड़छाड़ करते हैं।",
           "{st} में रोज़ छेड़छाड़ हो रही है, लड़कियां डरी हुई हैं।"],
          ["{lm} daily night kudikaranga thollai, ponnunga pogavae bayappadraanga.",
           "{st} la kindal panraanga daily, kavanichu action edunga."]),
    ],
    ("police", "Normal"): [
        # noise
        P(["Loud music from a function hall on {st} continues late at night; please ask them to reduce the noise.",
           "A marriage hall {lm} uses loudspeakers beyond the permitted time; kindly instruct them."],
          ["{st} பகுதியில் திருமண மண்டபத்தில் இரவு வரை ஒலிபெருக்கி சத்தம் அதிகம், குறைக்கச் சொல்லுங்கள்.",
           "{lm} விழாவில் அதிக சத்தத்துடன் பாட்டு போடுகிறார்கள், அனுமதி நேரத்தை மீறுகிறார்கள்."],
          ["{st} में एक समारोह में देर रात तक तेज़ आवाज़ में संगीत बजता है, कृपया आवाज़ कम करवाएं।",
           "{lm} शादी हॉल में लाउडस्पीकर तय समय के बाद भी बजते हैं।"],
          ["{st} la function hall la late night varaikkum loud speaker, sound kammi pannunga.",
           "{lm} kalyana mandapam la time mela speaker podraanga, solli vaanga."]),
        # parking / patrol
        P(["Vehicles are parked wrongly {lm} and block the lane; please take action on parking.",
           "Kindly arrange a night patrol on {st}, as a precaution."],
          ["{lm} வாகனங்கள் தவறாக நிறுத்தப்படுகின்றன, நடவடிக்கை எடுக்கவும்.",
           "{st} பகுதியில் இரவு ரோந்து அனுப்ப கோருகிறேன், முன்னெச்சரிக்கையாக."],
          ["{lm} गाड़ियां गलत जगह खड़ी की जाती हैं, पार्किंग पर कार्रवाई करें।",
           "एहतियात के तौर पर {st} में रात की गश्त शुरू करवाइए।"],
          ["{lm} vandi thappa park pannraanga, parking pathi action edunga.",
           "{st} la night patrol anuppunga, jaakkiradhaikkaga."]),
    ],
    # ------------------------------------------------------------------ revenue
    ("revenue", "Critical"): [
        # U9 flood
        P(["Flood water has entered houses on {st}; the water entered houses up to the knee and we are stranded.",
           "Flood in our colony {lm}; the waist-deep water has covered the street and old people are stranded upstairs."],
          ["{st} பகுதியில் வெள்ளம் வீட்டுக்குள் தண்ணீர் புகுந்துவிட்டது, நாங்கள் சிக்கி உள்ளோம்.",
           "{lm} வெள்ளம் காரணமாக வீடுகளில் இடுப்பளவு தண்ணீர், மக்கள் சிக்கி இருக்கிறார்கள்."],
          ["{st} में बाढ़ का पानी घरों में घुस गया है और लोग फंसे हुए हैं।",
           "{lm} कॉलोनी में बाढ़ आ गई है, घरों में पानी घुस गया, मदद चाहिए।"],
          ["{st} la veetukkulla thanni vandhuduchu, vellam, naanga maatikittom.",
           "{lm} vellam romba, veetukulla thanni, ellarum maatikitom."]),
        # U8 tree / wall fallen
        P(["A tree fell on a house on {st} and the remaining wall is damaged; the family is outside.",
           "Building cracked badly {lm}, wall about to fall on the neighbouring house."],
          ["{st} பகுதியில் மரம் சாய்ந்து வீட்டின் மேல் விழுந்துவிட்டது, சுவர் இடிந்து விழும் நிலையில் உள்ளது.",
           "{lm} பழைய கட்டிடம் விரிசல் விட்டு சுவர் இடிந்து விழும் நிலையில் உள்ளது, குடும்பங்கள் உள்ளே உள்ளன."],
          ["{st} में पेड़ गिर गया है और घर की दीवार गिरने वाली है।",
           "{lm} पुरानी इमारत की दीवार गिरने वाली है, परिवार अंदर रह रहे हैं।"],
          ["{st} la maram saanju veetu mela vizhundhuduchu, suvar idinju vizhura nilamai.",
           "{lm} pazhaya building suvar idinju vizhura nilamai la irukku, kudumbam ulla irukku."]),
    ],
    ("revenue", "High"): [
        # U20 certificate + deadline
        P(["My community certificate is pending and the last date for college admission is next week; please issue it soon.",
           "I need the income certificate for my scholarship application before the last date; the certificate is pending for a month."],
          ["என் சமூகச் சான்றிதழ் நிலுவையில் உள்ளது, கல்லூரி சேர்க்கை கடைசி தேதி அடுத்த வாரம்.",
           "உதவித்தொகை விண்ணப்பத்துக்கு வருமானச் சான்றிதழ் தேவை, கடைசி தேதி நெருங்குகிறது, இன்னும் கிடைக்கவில்லை."],
          ["मेरा प्रमाण पत्र लंबित है और दाखिले की आखिरी तारीख अगले हफ्ते है।",
           "परीक्षा फॉर्म के लिए आय प्रमाण पत्र चाहिए, आखिरी तारीख पास है, अभी तक नहीं मिला।"],
          ["En certificate pending, college admission kadaisi thethi next week, seekiram kudunga.",
           "Scholarship ku income certificate venum, last date nerungudhu, innum varala."]),
        # U21 eviction / land grab
        P(["We got an eviction notice for our house on {st} without any hearing; we may lose our home.",
           "Someone is trying to demolish our house after land grabbed by an encroacher {lm}; please protect us."],
          ["{st} பகுதியில் எங்கள் வீட்டை வெளியேற்ற நோட்டீஸ் வந்துள்ளது, ஆக்கிரமிப்பு என்று கூறுகிறார்கள்.",
           "{lm} எங்கள் நிலத்தை ஒருவர் ஆக்கிரமிப்பு செய்துள்ளார், வீட்டை இடிக்க முயல்கிறார்கள்."],
          ["{st} में हमारे घर को तोड़ने का नोटिस आया है, कब्ज़ा बताकर बेदखली की धमकी है।",
           "{lm} हमारी ज़मीन पर कब्ज़ा कर लिया गया है और घर तोड़ने का नोटिस मिला है।"],
          ["{st} la en veetuku eviction notice vandhuruku, aakramippu nu solraanga.",
           "{lm} engal nilatha yaaro aakramippu pannirukkaanga, veetai idikka paakraanga."]),
    ],
    ("revenue", "Normal"): [
        # patta name change
        P(["My patta still shows the old owner's name; please update the name.",
           "Kindly change the name in the land record of my plot on {st} after the sale deed."],
          ["என் பட்டாவில் பழைய உரிமையாளரின் பெயர் உள்ளது, பெயர் மாற்றம் செய்யவும்.",
           "{st} பகுதியில் உள்ள என் நிலத்தின் பட்டாவில் பெயர் மாற்ற வேண்டும்."],
          ["मेरे पट्टे में अब भी पुराने मालिक का नाम है, कृपया नाम बदलें।",
           "{st} में मेरे प्लॉट के रिकॉर्ड में नाम बदलवाने की कृपा करें।"],
          ["En patta la innum pazhaya owner name irukku, name maathunga.",
           "{st} la en nilam patta la name change pannanum."]),
        # ration card / certificate with no deadline
        P(["Please correct the address on my ration card, as the old house number is printed.",
           "I applied for a community certificate two months ago and it is still pending; please update me."],
          ["என் குடும்ப அட்டையில் முகவரி தவறாக உள்ளது, திருத்தம் செய்யவும்.",
           "சமூகச் சான்றிதழுக்கு விண்ணப்பித்து இரண்டு மாதங்கள் ஆகிவிட்டது, நிலை தெரிவிக்கவும்."],
          ["मेरे राशन कार्ड में पता गलत छपा है, कृपया सुधार करें।",
           "जाति प्रमाण पत्र के लिए दो महीने पहले आवेदन किया था, अभी लंबित है, कृपया बताएं।"],
          ["En ration card la address thappa irukku, correct pannunga.",
           "Community certificate ku apply panni rendu maasam aachu, status sollunga."]),
    ],
}
