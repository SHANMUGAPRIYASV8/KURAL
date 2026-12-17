# Petition triage test set: Tamil mixed with English

## Writer plan

| Slot | Writer (age, job, mood) | Form |
|---|---|---|
| TM-01 | 35 வயது, ஹோட்டல் பணியாளர் பெண், களைப்பு | WhatsApp புலம்பல் |
| TM-02 | 19 வயது, கல்லூரி மாணவி, பயம் | அவசரச் செய்தி |
| TM-03 | 57 வயது, பூக்கடைக்காரர், நிதானம் | ஒரு வாக்கியக் கோரிக்கை |
| TM-04 | 29 வயது, இளம் தாய், பதற்றம் | நடந்ததை வரிசையாகச் சொல்வது |
| TM-05 | 44 வயது, தனியார் tuition ஆசிரியர், எரிச்சல் | புகார் விவரிப்பு |
| TM-06 | 40 வயது, lorry driver, அவசரம் | நேரடி தகவல் |
| TM-07 | 62 வயது, ஆஸ்துமா உள்ள ஓய்வூதியர், அலுப்பு | கேள்வி வடிவம் |
| TM-08 | 33 வயது, auto driver, நடுக்கம் | பதற்றமான பேச்சு |
| TM-09 | 31 வயது, கணவர் (mobile shop), கோபம் | மனைவி சார்பில் புகார் |
| TM-10 | 48 வயது, தாய் (வீட்டு வேலை), கவலை | எளிய வேண்டுகோள் |
| TM-11 | 73 வயது, ஓய்வுபெற்ற கிராம அஞ்சலக ஊழியர், மிகப் பணிவு | நீண்ட முறையான கடிதம் |
| TM-12 | 27 வயது, IT ஊழியர், matter-of-fact | நிலை விசாரணை |
| TM-13 | 52 வயது, medical shop owner, கவலை | ஒரு வரிக் கோரிக்கை |
| TM-14 | 38 வயது, night shift security guard, சலிப்பு | சிறு புகார் |
| TM-15 | 46 வயது, பேருந்து நிலையக் கடைக்காரி, முகம் சுளிப்பு | நேரடிக் கோரிக்கை |
| TM-16 | 34 வயது, delivery boy, நகைச்சுவை | கிண்டல் செய்தி |
| TM-17 | 41 வயது, குடியிருப்போர் சங்கப் பொருளாளர், பணிவு | சங்கக் கடிதம் |
| TM-18 | 55 வயது, தையல் கடைக்காரர், விரக்தி | பல புகார் கலந்த பேச்சு |
| TM-19 | 50 வயது, பால்காரர், சுருக்கம் | ஒரே terse வரி |
| TM-20 | 23 வயது, TNPSC தேர்வர், ஆதங்கம் | சுருக்கமான SMS |

## Test set

| id | text | language | department | urgency | ward | dup_of | writer_initials | how_written | notes |
|---|---|---|---|---|---|---|---|---|---|
| TM-01 | Sir, ஸ்கூல் பின்னாடி தெருவுல pump motor ரிப்பேர் ஆகி அஞ்சு நாளாச்சு. Daily ரெண்டு water can வாங்குறோம், என் சம்பளம் அதுக்கே போகுது. Night duty முடிச்சு வந்து குளிக்கக்கூட தண்ணி இல்ல. பசங்க uniform துவைக்காம கிடக்கு. Motor-ஐ சீக்கிரம் ரெடி பண்ணுங்க please. | ta_mixed | water_supply | High | W07 |  |  | ai | Shared scenario S1; night-shift worker, can cost |
| TM-02 | Vegetable market கிட்ட footpath-ல ஒரு wire தாழ்வா தொங்கி காத்துக்கு spark ஆகுது, நான் tuition போகும்போது video கூட எடுத்தேன், நேத்து rain-ல இருந்து இப்படித்தான் இருக்கு, please யாராவது வாங்க! | ta_mixed | electricity | Critical | W12 |  |  | ai | Shared scenario S2; student who filmed it |
| TM-03 | Depot bus நிக்கிற corner-ல ஒரு புது dustbin வெச்சா பூக் கழிவைப் போட அவ்ளோ தூரம் நடக்க வேண்டாம்னு எங்க shop காரங்க எல்லாரும் request பண்றோம். | ta_mixed | sanitation | Normal | W03 |  |  | ai | Shared scenario S3; request only |
| TM-04 | நேத்து காலைல tap-ல வந்த தண்ணி brown colour-ல, ஒரே கப்பு. Filter பண்ணித்தான் குடுத்தேன். Night-ல இருந்து ரெண்டு பசங்களுக்கும் loose motion நிக்கல. பக்கத்து வீட்டு பாப்பாவுக்கும் அதே. Hospital-ல drip போட்டிருக்காங்க, தயவுசெஞ்சு பைப்பை check பண்ணுங்க. | ta_mixed | water_supply | Critical | W11 |  |  | ai | Drain water in drinking water, shown through events |
| TM-05 | Public exam நெருங்குது, ஆனா daily சாயங்காலம் 6 to 9 current cut. என்கிட்ட படிக்கிற 10th, 12th பசங்க mobile torch வெளிச்சத்துல எழுதுறாங்க. Inverter-உம் ஒரு மணி நேரத்துக்கு மேல தாங்கல. EB office-ல ரெண்டு தடவை complaint குடுத்தும் 'maintenance' அப்படின்னு ஒரே பதில். Exam முடியற வரைக்குமாவது evening cut பண்ணாதீங்க. | ta_mixed | electricity | High | W10 |  |  | ai | Daily power cuts during exam time |
| TM-06 | Storm-ல பெரிய வேப்பமரம் road-க்கு குறுக்க விழுந்து கிடக்குது, பக்கத்துல இன்னொரு மரமும் சாய்ஞ்சு எப்ப வேணா விழலாம் போல இருக்கு. Two-wheeler காரங்க அதுக்கு அடியில குனிஞ்சு போறாங்க. Cutting machine-ஓட team உடனே அனுப்புங்க. | ta_mixed | roads | Critical | W04 |  |  | ai | Fallen tree and a leaning one |
| TM-07 | தினமும் காலைல காலி site-ல garbage-ஐ கொளுத்தி விடுறாங்களே, அந்த smoke எல்லாம் வீட்டுக்குள்ள வந்தா inhaler வெச்சிருக்கிற நான் எங்க போய் மூச்சு விடுறது? | ta_mixed | sanitation | High | W06 |  |  | ai | Daily open garbage burning; smoke into houses |
| TM-08 | எங்க street-ல நேத்து night ரெண்டு gang அரிவாள், இரும்பு rod எல்லாம் எடுத்துட்டு சண்டை. இன்னைக்கும் அதுல ஒருத்தன் வீடு வீடா வந்து 'சாட்சி சொன்னா வெட்டுவேன்'னு மிரட்டுறான். Ladies யாரும் வெளிய வரல. Shop எல்லாம் shutter போட்டாச்சு. Police jeep உடனே வரணும் sir. | ta_mixed | police | Critical | W01 |  |  | ai | Armed fight last night; threats continuing |
| TM-09 | என் wife-க்கு எட்டாம் மாசம், night ஒரு மணிக்கு pain வந்து PHC-க்கு போனா duty doctor இல்ல, nurse 'private-க்கு போங்க'ன்னு சொல்லிட்டாங்க. Auto பிடிச்சு private hospital போய் பதினெட்டாயிரம் bill. Night doctor posting போடுங்க. | ta_mixed | health | High | W19 |  |  | ai | No night doctor; pregnant woman went private |
| TM-10 | பொண்ணுக்கு college admission-க்கு community certificate கேக்குறாங்க, last date இந்த 23-ஆம் தேதி. Online-ல apply பண்ணி பதினஞ்சு நாள் ஆச்சு, status இன்னும் 'pending'-னே காட்டுது. கொஞ்சம் சீக்கிரம் sign பண்ணிக் குடுங்க sir, பொண்ணு படிப்பு இதுலதான் இருக்கு. | ta_mixed | revenue | High | W15 |  |  | ai | Community certificate before admission last date |
| TM-11 | மதிப்பிற்குரிய Tahsildar ஐயா அவர்களுக்கு, வணக்கம். தங்களுடைய பொன்னான நேரத்தை எடுத்துக்கொள்வதற்கு முதலில் மன்னிக்கவும். என் தகப்பனார் பெயரில் இருக்கும் நிலத்தின் patta-வை என் பெயருக்கு மாற்றித் தரும்படி பணிவுடன் கேட்டுக்கொள்கிறேன். Death certificate, legal heir certificate, EC ஆகிய documents அனைத்தையும் இணைத்துள்ளேன். என் சகோதரிகள் இருவரும் எழுத்துப்பூர்வமாக சம்மதம் தெரிவித்துள்ளார்கள். ஏதேனும் form விடுபட்டிருந்தால் தெரிவித்தால் உடனே கொண்டு வருகிறேன். தங்கள் அலுவலக ஊழியர்கள் அனைவருக்கும் என் நல்வாழ்த்துகள். / இப்படிக்கு, / தங்கள் பணிவுள்ள | ta_mixed | revenue | Normal | W02 |  |  | ai | Patta name change; very polite and long |
| TM-12 | New water connection-க்கு apply பண்ணி one month ஆகுது, application number WS-TEST-2093, இப்ப status என்னன்னு சொல்ல முடியுமா? | ta_mixed | water_supply | Normal | W14 |  |  | ai | Status of new connection |
| TM-13 | Main bazaar street-ல bike, share auto எல்லாம் ரொம்ப speed-ஆ போறதால எங்க shop முன்னாடி ஒரு speed breaker போட்டுக் குடுத்தா customers road cross பண்ண easy-ஆ இருக்கும். | ta_mixed | roads | Normal | W08 |  |  | ai | Speed breaker on busy street; no school or children |
| TM-14 | Night பன்னெண்டு மணிக்கு மேல பசங்க bike race விடுறாங்க, silencer சத்தத்துல area-வே எழுந்துக்குது. Weekend-ல ஒரு patrol போட்டா நல்லா இருக்கும். | ta_mixed | police | Normal | W16 |  |  | ai | Night bike racing; asks for patrol |
| TM-15 | Bus stand-ல இருக்கிற public toilet உள்ள கால் வைக்க முடியல, smell shop வரைக்கும் வருது. Cleaning staff-ஐ daily ரெண்டு வேளை அனுப்புங்க, phenyl போடுங்க. | ta_mixed | sanitation | Normal | W05 |  |  | ai | Public toilet cleaning |
| TM-16 | இந்த மாச current bill பார்த்து நான் shock ஆயிட்டேன் boss, room-ல ஒரு fan ஒரு bulb-க்கு ரெண்டாயிரத்து முன்னூறா, meter-ஐ கொஞ்சம் recheck பண்ணுங்க 😅 | ta_mixed | electricity | Normal | W18 |  |  | ai | Trap: figurative shock; high bill |
| TM-17 | எங்கள் Lake View colony residents சார்பாக ஒரு request: மழைக்குப் பிறகு கொசு அதிகமாகியிருப்பதால், இந்த week-ல் ஒரு முறை mosquito spray அடிக்க ஏற்பாடு செய்யவும். யாருக்கும் fever இல்லை, முன்னெச்சரிக்கைக்காகத்தான். | ta_mixed | health | Normal | W20 |  |  | ai | Mosquito spray request |
| TM-18 | மூணு நாளா எங்க line-ல water வரல, பக்கத்து area-ல இருந்து cycle-ல குடம் கட்டிக் கொண்டு வரேன், முட்டி வலிக்குது. Ward councillor 'நாளைக்கு சரியாயிடும்'னு ரெண்டு வாட்டி சொல்லிட்டார். அப்படியே அந்த corner street light-உம் எரியல, அதையும் பாருங்க. ஆனா first தண்ணி sir, please. | ta_mixed | water_supply | High | W17 |  |  | ai | Two problems: no water (main) and street light; second department: electricity |
| TM-19 | Current wire அறுந்து milk booth road-ல கிடக்கு, storm-ல விழுந்தது, urgent-ஆ line cut பண்ணுங்க. | ta_mixed | electricity | Critical | W13 |  |  | ai | Live wire on road after storm; one terse line |
| TM-20 | அண்ணா எங்க area-ல evening ஆனா power போயிடுது, 3 hours கழிச்சுதான் வருது.. TNPSC mock test online-ல எழுத முடியல, inverter வாங்க வசதி இல்ல, EB-ல கொஞ்சம் சொல்லுங்க pls | ta_mixed | electricity | High | W10 | TM-05 |  | ai | Duplicate of TM-05: same ward, same evening power cuts |
