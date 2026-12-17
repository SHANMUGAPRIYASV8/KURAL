# TEST_PROMPTS: prompts for writing the 80 test petitions
> **What:** the guide and four copy-paste prompts (English, Tamil, Hindi, Tamil mixed with English) teammates use to write the 80-petition test set, with the rules for checking and recording how each petition was made.
> **Read when:** writing or checking test petitions, or writing any claim about how the test set was made.
> **Cap:** 320 lines.

## Read this first (for the writers, 5 minutes)
**"Hand-written" here means typed on a computer or phone by a teammate, NOT on paper and NOT by an AI.** Petitions written by a person are what make our accuracy believable (deck promise, D6).

**Best way (no AI), about 1 hour for 20:** open the prompt for your language below and use only its 20-row slot list as a checklist. For each slot, write the petition yourself, the way someone you know would write it. Base them on real kinds of problems you have seen in your area or in the news, but **in your own words, with no real names, phone numbers or addresses**. Copying real petitions or news text is not allowed: real citizen data is banned by the event rules.

**If you do use AI:** use ChatGPT or Gemini (not Claude, which wrote our training data), a new chat per prompt, paste the whole prompt, then read and fix every row. Write at least 5 of the 20 yourself anyway.

**Can't type Tamil? Type the sounds in English letters and let the keyboard convert them** (`thanni varala` → `தண்ணி வரல`), or speak Tamil into the phone's voice typing. Both count as `human`: you are still the writer. Setup (menu names vary slightly):
- Android, Gboard: Settings → System → Languages & input → On-screen keyboard → Gboard → Languages → Add keyboard → Tamil → the layout that converts English letters to Tamil ("abc → தமிழ்"). Switch with 🌐; voice typing with 🎤.
- iPhone: Settings → General → Keyboard → Keyboards → Add New Keyboard → Tamil → Anjal (phonetic). Switch with 🌐; dictation with 🎤.
- Mac: System Settings → Keyboard → Text Input → Edit → + → Tamil → Anjal. Switch with 🌐 or Control-Space.
Write straight into the Google Sheets app or the sheet in a browser.

**Hindi rows (HI) if nobody on the team speaks Hindi:** write the petition in English for that row's department and twist, translate it with Google Translate, paste the Hindi into `text`, set `how_written` = `ai` and `notes` = "machine-translated from English". We then report Hindi as machine-translated, never as human-written (D26). If a Hindi speaker writes them instead (Gboard has a Hindi keyboard that works the same way), they count as `human`.

**Rules either way:**
1. Read every row like a clerk would. If it doesn't sound like a real person, rewrite it. Tamil and Tamil-mixed rows are checked by a Tamil speaker, Hindi rows by someone who reads Hindi.
2. Check the labels with the definitions in the prompt. Your label wins over the AI's.
3. Fill `how_written` honestly for every row: `human` (you wrote it), `ai_edited` (AI draft you changed), `ai` (AI draft unchanged). We report accuracy on the human rows separately, so honesty costs nothing.
4. **File format:** one shared Google Sheet with exactly these columns in this order: `id, text, language, department, urgency, ward, dup_of, writer_initials, how_written, notes`. One petition per row, the whole petition in the `text` cell. When done: File → Download → **Comma-separated values (.csv)**. (Google Sheets saves Tamil and Hindi correctly. If you use Excel, choose "CSV UTF-8", or Tamil turns into ????.) Send that one file; it goes in the repo as `data/test_template.csv`. **Also fine:** a `.md` (or `.txt`) file holding the table the prompt outputs, one file per writer, saved in `data/test_md/`. Then run `uv run python -m kural.import_md_tables data/test_md/*.md` (writes `data/test_filled.csv`, takes ward and dup_of from the slot sheet, and prints every department or urgency that differs from the slot so a human can check it) and `uv run python -m kural.import_test_csv data/test_filled.csv`. Set `how_written` honestly in the file before converting: `ai` if the AI wrote it, `ai_edited` if a person changed it a lot, `human` only if a person typed it.
5. After you send it, never change it, and don't show these petitions to any AI we use for building. A test the model has seen is no test.

## Prompt 1: English
```text
You are helping build a TEST SET for a petition-triage tool used by a municipal grievance office in Tamil Nadu, India. Citizens send complaints; the tool must route each to a department and judge urgency. I need 20 realistic citizen petitions in English (Indian English). They must read like real people wrote them on a bad day, NOT like a template with the words swapped.

LABELS (use exactly these words)
Departments (7): water_supply, roads, electricity, sanitation, health, police, revenue.
- Street lights and electric poles → electricity. Stray dogs, PHC/hospital, disease → health. Garbage, drains, sewage, manholes, public toilets → sanitation. Floods in homes, land, patta, certificates, ration card, eviction → revenue.
Urgency (3):
- Critical = danger to life or health RIGHT NOW (live wire, fire, sewage in drinking water, many people falling ill, violence or threat happening, open pit people can fall into, wall/tree about to fall, flood inside homes, missing child).
- High = an essential service is out, or the problem is getting worse (no water or power, overflowing drain, deep pothole causing accidents, no doctor/medicine, repeated theft or harassment, certificate needed before a deadline, eviction threat).
- Normal = everything else (requests, paperwork, small repairs, one-off nuisances, things already fixed).

WRITE EXACTLY THESE 20 SLOTS (department / urgency / twist). The twist is mandatory.
EN-01 water_supply / High / shared scenario S1 (ward W07)
EN-02 electricity / Critical / shared scenario S2 (ward W12)
EN-03 sanitation / Normal / shared scenario S3 (ward W03)
EN-04 roads / Critical / show danger only through what happened (an open pit near a curve, a bike fell in at night); do not use the words "danger" or "urgent"
EN-05 health / Critical / many people in one area falling ill at once, told as a long rambling letter
EN-06 police / High / repeated harassment at a bus stop, written by a parent on behalf of their daughter
EN-07 revenue / High / a certificate needed before a scholarship or admission last date, formal letter
EN-08 water_supply / Normal / wrong water bill, WhatsApp style, spelling mistakes
EN-09 roads / Normal / speed-breaker request near a school (mentions children but nothing dangerous happened: a trap for the tool)
EN-10 electricity / Normal / complaint about a high bill using figurative words like "shocked" or "burning a hole in my pocket" (a trap: not a real shock)
EN-11 sanitation / High / garbage not collected for over a week, angry one-liner
EN-12 health / High / no doctor at the health centre at night, written as questions
EN-13 police / Normal / loud music at a wedding last Sunday (already over), asking for a rule for the future
EN-14 revenue / Normal / patta name transfer pending for months, polite and tired
EN-15 electricity / High / TWO problems: daily evening power cuts AND a broken street light; the power cut is the main ask
EN-16 water_supply / Critical / tap water dirty, yellow and smelly and a child fell sick; never say "sewage" directly
EN-17 sanitation / Critical / a drain without a lid where children play
EN-18 roads / High / road dug for a pipeline and left unrepaired for weeks, two small accidents, "this is my third complaint"
EN-19 police / Critical / a drunk neighbour threatening a family with a knife, hit someone yesterday, still threatening
EN-20 sanitation / High / DUPLICATE of EN-11 (same ward, same garbage problem), a different resident, dup_of = EN-11

SHARED SCENARIOS (other writers are describing the same incidents in other languages; write it as a DIFFERENT resident telling it their own way, with different details emphasised. Do not translate this text.)
- S1 (ward W07): in the street behind the government school, no tap water for about five days because the pump motor broke; families are buying water cans.
- S2 (ward W12): near the vegetable market, after last night's rain an electric wire is hanging low over the footpath and sparks when the wind blows.
- S3 (ward W03): near the bus depot, residents want a new garbage bin at the street corner because the nearest one is far away (just a request, nothing overflowing).

VARIETY RULES (this is the whole point; follow all of them)
1. Every petition gets a different writer: vary age, job (auto driver, teacher, retired clerk, shop owner, homemaker, student, nurse, daily-wage worker, residents' association secretary...), education and mood (polite, tired, angry, sarcastic, desperate, matter-of-fact).
2. Vary the form: formal letter (To / Sub / Respected Sir / Thanking you), short WhatsApp-style message, a one-line complaint, a long rambling letter where the real problem appears only in the middle, a question ("why has nobody come?"), a complaint written on behalf of someone else.
3. Vary length: at least 4 petitions of ONE sentence, at least 4 of 5 or more sentences, the rest in between.
4. Never start two petitions the same way. No more than 3 may use a formal salutation. Do not reuse the same closing line.
5. Do not always name the problem with its obvious word. In several petitions show it through consequences ("my son got a shock touching the gate", "we have been carrying pots from the next street since Monday").
6. Add realistic, irrelevant detail in some: landmarks, a shop name, a previous complaint ("this is my third complaint"), what the ward councillor said, a made-up reference number.
7. Include messiness where natural: spelling mistakes, missing punctuation, mixing in English words, repetition. Not every petition — only where that writer would do it.
8. Use only made-up first names or no names at all. NO phone numbers, NO Aadhaar numbers, NO real house addresses, NO real people.
9. Make the duplicate slots truly the same incident (same ward, same place, same problem) but told by a different person with different words and details.
10. LANGUAGE: Indian English across the full range: excellent formal English, plain simple English, and broken English ("water not coming since 4 days", "kindly do the needful"). Some SMS style ("pls", "u", "plz sir"). A few may drop in a Tamil word written in English letters (amma, thatha, sir please), but the petition stays English.

OUTPUT
First, a short plan: one line per slot giving the writer (age, job, mood) and the form you chose; check that no two lines are alike.
Then ONE table with exactly these columns, one row per slot:
id | text | language | department | urgency | ward | dup_of | writer_initials | how_written | notes
- id: EN-01 to EN-20. language: en. ward: W01 to W20 (use the slot's ward when given; otherwise pick any, but duplicates share their original's ward).
- dup_of: the id of the original for duplicate slots (given in the slot), else empty. writer_initials: leave empty. how_written: ai. notes: the twist used, and for two-problem petitions the second department.
- Put the full petition in the text cell on one line (no line breaks inside a cell; use " / " where a letter would break lines).
Finally, re-read your 20 petitions: if any two have the same structure or opening, or any reads like a template, rewrite it and show the corrected table only once, at the end.
```

## Prompt 2: Tamil (Tamil script)
```text
You are helping build a TEST SET for a petition-triage tool used by a municipal grievance office in Tamil Nadu, India. Citizens send complaints; the tool must route each to a department and judge urgency. I need 20 realistic citizen petitions in Tamil, written in Tamil script. They must read like real people wrote them on a bad day, NOT like a template with the words swapped.

LABELS (use exactly these words)
Departments (7): water_supply, roads, electricity, sanitation, health, police, revenue.
- Street lights and electric poles → electricity. Stray dogs, PHC/hospital, disease → health. Garbage, drains, sewage, manholes, public toilets → sanitation. Floods in homes, land, patta, certificates, ration card, eviction → revenue.
Urgency (3):
- Critical = danger to life or health RIGHT NOW (live wire, fire, sewage in drinking water, many people falling ill, violence or threat happening, open pit people can fall into, wall/tree about to fall, flood inside homes, missing child).
- High = an essential service is out, or the problem is getting worse (no water or power, overflowing drain, deep pothole causing accidents, no doctor/medicine, repeated theft or harassment, certificate needed before a deadline, eviction threat).
- Normal = everything else (requests, paperwork, small repairs, one-off nuisances, things already fixed).

WRITE EXACTLY THESE 20 SLOTS (department / urgency / twist). The twist is mandatory.
TA-01 water_supply / High / shared scenario S1 (ward W07)
TA-02 electricity / Critical / shared scenario S2 (ward W12)
TA-03 sanitation / Normal / shared scenario S3 (ward W03)
TA-04 water_supply / High / pump motor repair, no water for days, elderly people carrying pots; formal மனு
TA-05 electricity / Critical / smoke and a loud noise from a transformer during rain; describe what people saw and heard
TA-06 roads / High / a small bridge or culvert damaged after rain, school vans still use it
TA-07 sanitation / High / sewage overflowing to house entrances, spoken Tamil, annoyed
TA-08 health / High / yesterday a snake bite victim had to go far because the PHC had no anti-venom (the emergency is over; the complaint is about the missing medicine)
TA-09 police / High / repeated chain snatching on one street, written on behalf of a women's self-help group
TA-10 revenue / Critical / flood water inside houses, families on terraces
TA-11 revenue / Normal / ration card name correction
TA-12 water_supply / Normal / new water connection request, long and polite
TA-13 electricity / Normal / meter shifting request, one line
TA-14 roads / Normal / street name board missing, mild sarcasm
TA-15 health / Normal / mosquito fogging request, mentions dengue LAST year (a trap: nothing happening now)
TA-16 police / Normal / cars parked blocking a gate every evening
TA-17 sanitation / Normal / TWO requests: a new dustbin and a change in garbage pickup time
TA-18 health / High / a stray dog bit a child
TA-19 water_supply / Critical / TWO problems: drainage mixing into drinking water AND the road dug up; the water is the main ask
TA-20 sanitation / High / DUPLICATE of TA-07 (same ward, same overflow), a different resident, dup_of = TA-07

SHARED SCENARIOS (other writers are describing the same incidents in other languages; write it as a DIFFERENT resident telling it their own way, with different details emphasised. Do not translate this text.)
- S1 (ward W07): in the street behind the government school, no tap water for about five days because the pump motor broke; families are buying water cans.
- S2 (ward W12): near the vegetable market, after last night's rain an electric wire is hanging low over the footpath and sparks when the wind blows.
- S3 (ward W03): near the bus depot, residents want a new garbage bin at the street corner because the nearest one is far away (just a request, nothing overflowing).

VARIETY RULES (this is the whole point; follow all of them)
1. Every petition gets a different writer: vary age, job (auto driver, teacher, retired clerk, shop owner, homemaker, student, nurse, daily-wage worker, residents' association secretary...), education and mood (polite, tired, angry, sarcastic, desperate, matter-of-fact).
2. Vary the form: formal letter (To / Sub / Respected Sir / Thanking you), short WhatsApp-style message, a one-line complaint, a long rambling letter where the real problem appears only in the middle, a question ("why has nobody come?"), a complaint written on behalf of someone else.
3. Vary length: at least 4 petitions of ONE sentence, at least 4 of 5 or more sentences, the rest in between.
4. Never start two petitions the same way. No more than 3 may use a formal salutation. Do not reuse the same closing line.
5. Do not always name the problem with its obvious word. In several petitions show it through consequences ("my son got a shock touching the gate", "we have been carrying pots from the next street since Monday").
6. Add realistic, irrelevant detail in some: landmarks, a shop name, a previous complaint ("this is my third complaint"), what the ward councillor said, a made-up reference number.
7. Include messiness where natural: spelling mistakes, missing punctuation, mixing in English words, repetition. Not every petition — only where that writer would do it.
8. Use only made-up first names or no names at all. NO phone numbers, NO Aadhaar numbers, NO real house addresses, NO real people.
9. Make the duplicate slots truly the same incident (same ward, same place, same problem) but told by a different person with different words and details.
10. LANGUAGE: Tamil in Tamil script only. Mix registers: some formal written Tamil petitions (மனு style: பொருள், ஐயா, இப்படிக்கு), some spoken Tamil written in Tamil script (வரல, இருக்கு, பண்ணுங்க), and several with English words inside, written either in Tamil script (கரண்ட், பைப், லாரி) or in English letters (EB, motor, PHC). Use place words a Tamil Nadu resident would use. Do not write any petition fully in English.

OUTPUT
First, a short plan: one line per slot giving the writer (age, job, mood) and the form you chose; check that no two lines are alike.
Then ONE table with exactly these columns, one row per slot:
id | text | language | department | urgency | ward | dup_of | writer_initials | how_written | notes
- id: TA-01 to TA-20. language: ta. ward: W01 to W20 (use the slot's ward when given; otherwise pick any, but duplicates share their original's ward).
- dup_of: the id of the original for duplicate slots (given in the slot), else empty. writer_initials: leave empty. how_written: ai. notes: the twist used, and for two-problem petitions the second department.
- Put the full petition in the text cell on one line (no line breaks inside a cell; use " / " where a letter would break lines).
Finally, re-read your 20 petitions: if any two have the same structure or opening, or any reads like a template, rewrite it and show the corrected table only once, at the end.
```

## Prompt 3: Hindi (Devanagari)
```text
You are helping build a TEST SET for a petition-triage tool used by a municipal grievance office in Tamil Nadu, India. Citizens send complaints; the tool must route each to a department and judge urgency. I need 20 realistic citizen petitions in Hindi, written in Devanagari script. They must read like real people wrote them on a bad day, NOT like a template with the words swapped.

LABELS (use exactly these words)
Departments (7): water_supply, roads, electricity, sanitation, health, police, revenue.
- Street lights and electric poles → electricity. Stray dogs, PHC/hospital, disease → health. Garbage, drains, sewage, manholes, public toilets → sanitation. Floods in homes, land, patta, certificates, ration card, eviction → revenue.
Urgency (3):
- Critical = danger to life or health RIGHT NOW (live wire, fire, sewage in drinking water, many people falling ill, violence or threat happening, open pit people can fall into, wall/tree about to fall, flood inside homes, missing child).
- High = an essential service is out, or the problem is getting worse (no water or power, overflowing drain, deep pothole causing accidents, no doctor/medicine, repeated theft or harassment, certificate needed before a deadline, eviction threat).
- Normal = everything else (requests, paperwork, small repairs, one-off nuisances, things already fixed).

WRITE EXACTLY THESE 20 SLOTS (department / urgency / twist). The twist is mandatory.
HI-01 water_supply / High / shared scenario S1 (ward W07)
HI-02 electricity / Critical / shared scenario S2 (ward W12)
HI-03 sanitation / Normal / shared scenario S3 (ward W03)
HI-04 electricity / High / no power for two days in hot weather, an elderly parent at home
HI-05 water_supply / High / a burst pipeline wasting water for a week, written as questions
HI-06 sanitation / Critical / an open manhole on a main road hidden under rainwater
HI-07 health / Critical / many people in a workers' colony vomiting after drinking water (department is genuinely debatable; choose health and say why in notes)
HI-08 police / Critical / a child missing since evening, desperate and short
HI-09 roads / High / a deep pothole, two accidents this week
HI-10 revenue / High / eviction notice to roadside houses giving one week
HI-11 revenue / Normal / income certificate delayed, no deadline mentioned
HI-12 roads / Normal / road resurfacing request inside a long story about the neighbourhood
HI-13 electricity / Normal / wrong electricity bill
HI-14 health / Normal / a question about PHC opening hours
HI-15 police / High / drunk men near a liquor shop harassing women every night
HI-16 water_supply / Normal / low water pressure on some days only
HI-17 sanitation / High / a drain blocked for a week, stagnant water, mosquitoes
HI-18 electricity / Normal / thanks for fixing the fallen wire last week; now only one street light is out (a trap: the danger is over)
HI-19 health / High / no diabetes medicine at the PHC for a month
HI-20 roads / High / DUPLICATE of HI-09 (same ward, same pothole), a different resident, dup_of = HI-09

SHARED SCENARIOS (other writers are describing the same incidents in other languages; write it as a DIFFERENT resident telling it their own way, with different details emphasised. Do not translate this text.)
- S1 (ward W07): in the street behind the government school, no tap water for about five days because the pump motor broke; families are buying water cans.
- S2 (ward W12): near the vegetable market, after last night's rain an electric wire is hanging low over the footpath and sparks when the wind blows.
- S3 (ward W03): near the bus depot, residents want a new garbage bin at the street corner because the nearest one is far away (just a request, nothing overflowing).

VARIETY RULES (this is the whole point; follow all of them)
1. Every petition gets a different writer: vary age, job (auto driver, teacher, retired clerk, shop owner, homemaker, student, nurse, daily-wage worker, residents' association secretary...), education and mood (polite, tired, angry, sarcastic, desperate, matter-of-fact).
2. Vary the form: formal letter (To / Sub / Respected Sir / Thanking you), short WhatsApp-style message, a one-line complaint, a long rambling letter where the real problem appears only in the middle, a question ("why has nobody come?"), a complaint written on behalf of someone else.
3. Vary length: at least 4 petitions of ONE sentence, at least 4 of 5 or more sentences, the rest in between.
4. Never start two petitions the same way. No more than 3 may use a formal salutation. Do not reuse the same closing line.
5. Do not always name the problem with its obvious word. In several petitions show it through consequences ("my son got a shock touching the gate", "we have been carrying pots from the next street since Monday").
6. Add realistic, irrelevant detail in some: landmarks, a shop name, a previous complaint ("this is my third complaint"), what the ward councillor said, a made-up reference number.
7. Include messiness where natural: spelling mistakes, missing punctuation, mixing in English words, repetition. Not every petition — only where that writer would do it.
8. Use only made-up first names or no names at all. NO phone numbers, NO Aadhaar numbers, NO real house addresses, NO real people.
9. Make the duplicate slots truly the same incident (same ward, same place, same problem) but told by a different person with different words and details.
10. LANGUAGE: Hindi in Devanagari only. The writers are Hindi speakers living in a Tamil Nadu city (migrant workers, transferred employees, students, shopkeepers), so local place words appear. Mix registers: some formal letters (सेवा में, विषय, महोदय, सविनय निवेदन), some everyday Hindi with English words in Devanagari (लाइट, पाइपलाइन, मीटर), a few with English words in Latin letters (EB office, PHC). Do not write any petition fully in English or in Latin-letter Hindi.

OUTPUT
First, a short plan: one line per slot giving the writer (age, job, mood) and the form you chose; check that no two lines are alike.
Then ONE table with exactly these columns, one row per slot:
id | text | language | department | urgency | ward | dup_of | writer_initials | how_written | notes
- id: HI-01 to HI-20. language: hi. ward: W01 to W20 (use the slot's ward when given; otherwise pick any, but duplicates share their original's ward).
- dup_of: the id of the original for duplicate slots (given in the slot), else empty. writer_initials: leave empty. how_written: ai. notes: the twist used, and for two-problem petitions the second department.
- Put the full petition in the text cell on one line (no line breaks inside a cell; use " / " where a letter would break lines).
Finally, re-read your 20 petitions: if any two have the same structure or opening, or any reads like a template, rewrite it and show the corrected table only once, at the end.
```

## Prompt 4: Tamil mixed with English words (Tamil script)
```text
You are helping build a TEST SET for a petition-triage tool used by a municipal grievance office in Tamil Nadu, India. Citizens send complaints; the tool must route each to a department and judge urgency. I need 20 realistic citizen petitions in Tamil written in Tamil script, mixed with English words the way people really write and type in Tamil Nadu. They must read like real people wrote them on a bad day, NOT like a template with the words swapped.

LABELS (use exactly these words)
Departments (7): water_supply, roads, electricity, sanitation, health, police, revenue.
- Street lights and electric poles → electricity. Stray dogs, PHC/hospital, disease → health. Garbage, drains, sewage, manholes, public toilets → sanitation. Floods in homes, land, patta, certificates, ration card, eviction → revenue.
Urgency (3):
- Critical = danger to life or health RIGHT NOW (live wire, fire, sewage in drinking water, many people falling ill, violence or threat happening, open pit people can fall into, wall/tree about to fall, flood inside homes, missing child).
- High = an essential service is out, or the problem is getting worse (no water or power, overflowing drain, deep pothole causing accidents, no doctor/medicine, repeated theft or harassment, certificate needed before a deadline, eviction threat).
- Normal = everything else (requests, paperwork, small repairs, one-off nuisances, things already fixed).

WRITE EXACTLY THESE 20 SLOTS (department / urgency / twist). The twist is mandatory.
TM-01 water_supply / High / shared scenario S1 (ward W07)
TM-02 electricity / Critical / shared scenario S2 (ward W12)
TM-03 sanitation / Normal / shared scenario S3 (ward W03)
TM-04 water_supply / Critical / drinking water mixed with drain water, children with loose motion; show it through what happened
TM-05 electricity / High / daily power cut for hours during students' exam time
TM-06 roads / Critical / a big tree fell across the road after a storm and another one is leaning
TM-07 sanitation / High / garbage burnt in the open every day, smoke into houses
TM-08 police / Critical / a fight with weapons in the street last night and threats still going on
TM-09 health / High / no night doctor at the PHC, a pregnant woman had to go to a private hospital
TM-10 revenue / High / community certificate needed before a college admission last date
TM-11 revenue / Normal / patta name change, very polite and very long
TM-12 water_supply / Normal / asking the status of a new connection application
TM-13 roads / Normal / speed-breaker request on a busy street (no school, no children mentioned)
TM-14 police / Normal / youngsters racing bikes at night, asking for a patrol
TM-15 sanitation / Normal / public toilet cleaning request
TM-16 electricity / Normal / a figurative complaint about a high bill, like "current bill பார்த்து shock ஆயிட்டேன்" (a trap: not a real shock)
TM-17 health / Normal / mosquito spray request
TM-18 water_supply / High / TWO problems: no water for three days AND a street light out; water is the main ask
TM-19 electricity / Critical / a current wire lying on the road after a storm, one terse line
TM-20 electricity / High / DUPLICATE of TM-05 (same ward, same power cuts), a different resident, dup_of = TM-05

SHARED SCENARIOS (other writers are describing the same incidents in other languages; write it as a DIFFERENT resident telling it their own way, with different details emphasised. Do not translate this text.)
- S1 (ward W07): in the street behind the government school, no tap water for about five days because the pump motor broke; families are buying water cans.
- S2 (ward W12): near the vegetable market, after last night's rain an electric wire is hanging low over the footpath and sparks when the wind blows.
- S3 (ward W03): near the bus depot, residents want a new garbage bin at the street corner because the nearest one is far away (just a request, nothing overflowing).

VARIETY RULES (this is the whole point; follow all of them)
1. Every petition gets a different writer: vary age, job (auto driver, teacher, retired clerk, shop owner, homemaker, student, nurse, daily-wage worker, residents' association secretary...), education and mood (polite, tired, angry, sarcastic, desperate, matter-of-fact).
2. Vary the form: formal letter (To / Sub / Respected Sir / Thanking you), short WhatsApp-style message, a one-line complaint, a long rambling letter where the real problem appears only in the middle, a question ("why has nobody come?"), a complaint written on behalf of someone else.
3. Vary length: at least 4 petitions of ONE sentence, at least 4 of 5 or more sentences, the rest in between.
4. Never start two petitions the same way. No more than 3 may use a formal salutation. Do not reuse the same closing line.
5. Do not always name the problem with its obvious word. In several petitions show it through consequences ("my son got a shock touching the gate", "we have been carrying pots from the next street since Monday").
6. Add realistic, irrelevant detail in some: landmarks, a shop name, a previous complaint ("this is my third complaint"), what the ward councillor said, a made-up reference number.
7. Include messiness where natural: spelling mistakes, missing punctuation, mixing in English words, repetition. Not every petition — only where that writer would do it.
8. Use only made-up first names or no names at all. NO phone numbers, NO Aadhaar numbers, NO real house addresses, NO real people.
9. Make the duplicate slots truly the same incident (same ward, same place, same problem) but told by a different person with different words and details.
10. LANGUAGE: Tamil in Tamil script, with English words mixed in naturally, as people really write: some English words in English letters (EB office, complaint, motor, PHC, sir, please, ward councillor, current bill) and some written in Tamil script (கரண்ட், பைப், லாரி, கம்ப்ளைண்ட்). Every petition must contain at least 3 English words; some should be heavily mixed ("EB office-ல மூணு தடவை complaint கொடுத்தும் current இன்னும் வரல"). Mostly spoken-style Tamil (வரல, இருக்கு, பண்ணுங்க), a few more formal. Never write a whole petition in English, and never type Tamil words in English letters.

OUTPUT
First, a short plan: one line per slot giving the writer (age, job, mood) and the form you chose; check that no two lines are alike.
Then ONE table with exactly these columns, one row per slot:
id | text | language | department | urgency | ward | dup_of | writer_initials | how_written | notes
- id: TM-01 to TM-20. language: ta_mixed. ward: W01 to W20 (use the slot's ward when given; otherwise pick any, but duplicates share their original's ward).
- dup_of: the id of the original for duplicate slots (given in the slot), else empty. writer_initials: leave empty. how_written: ai. notes: the twist used, and for two-problem petitions the second department.
- Put the full petition in the text cell on one line (no line breaks inside a cell; use " / " where a letter would break lines).
Finally, re-read your 20 petitions: if any two have the same structure or opening, or any reads like a template, rewrite it and show the corrected table only once, at the end.
```

## For the planner (not for writers)
- Coverage per language: 20 rows, all 7 departments, about 5 Critical / 7–8 High / 7–8 Normal. Traps: figurative "shock", past or fixed danger, "school/children" with no danger, a debatable department (HI-07).
- Cross-language duplicates: S1, S2, S3 are each written in all 4 languages. After import, set `dup_of` for the ta/hi/ta_mixed S-rows to the EN row (EN-01, EN-02, EN-03): 9 cross-language pairs, plus 4 same-language pairs (EN-20, TA-20, HI-20, TM-20).
- Report accuracy for all rows AND for `how_written = human` rows only.
