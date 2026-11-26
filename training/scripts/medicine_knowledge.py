"""
Common Indian medicines lexicon (generic + popular brand names).

Used by:
  * Prescription OCR — fuzzy "lexicon search" to correct OCR errors in medicine names
    (idea from "Recognition of Handwritten Medical Prescription using CNN Bi-LSTM with Lexicon Search").
  * Chat — offline medicine information answers.

Educational information only; dosing must always come from the prescription / label.
Run: python training/scripts/medicine_knowledge.py -> backend/knowledge/medicines.json
"""
import json
from pathlib import Path

# generic, class, use_en, use_hi, brands, caution_en
M = [
    ("Paracetamol", "Analgesic / antipyretic", "Fever and mild to moderate pain", "बुखार और हल्का-मध्यम दर्द", ["Crocin", "Dolo", "Calpol", "Pacimol", "P-500", "Dolo 650", "Sumo L"], "Do not exceed the label's daily maximum; avoid with heavy alcohol use or liver disease."),
    ("Ibuprofen", "NSAID painkiller", "Pain, swelling, fever", "दर्द, सूजन, बुखार", ["Brufen", "Ibugesic", "Combiflam"], "Take after food; avoid in dengue, stomach ulcer, kidney disease, late pregnancy."),
    ("Diclofenac", "NSAID painkiller", "Joint, muscle and back pain", "जोड़, मांसपेशी और कमर दर्द", ["Voveran", "Dynapar", "Volini"], "Take after food; can irritate stomach and affect kidneys."),
    ("Aceclofenac", "NSAID painkiller", "Pain and inflammation in arthritis", "गठिया में दर्द और सूजन", ["Zerodol", "Hifenac", "Aceclo"], "Take after food; avoid with stomach ulcers."),
    ("Nimesulide", "NSAID painkiller", "Short-term pain and fever in adults", "वयस्कों में थोड़े समय के लिए दर्द और बुखार", ["Nise", "Nimulid"], "Not for children under 12; can affect the liver."),
    ("Aspirin", "Antiplatelet / NSAID", "Heart attack and stroke prevention (low dose)", "हार्ट अटैक/स्ट्रोक से बचाव (कम डोज़)", ["Ecosprin", "Disprin", "Loprin"], "Avoid in dengue and children; can cause stomach bleeding."),
    ("Tramadol", "Opioid analgesic", "Moderate to severe pain", "मध्यम से तेज़ दर्द", ["Ultracet", "Tramazac", "Contramal"], "Prescription only; can cause drowsiness and dependence."),
    ("Amoxicillin", "Penicillin antibiotic", "Bacterial infections (throat, ear, chest, teeth)", "बैक्टीरियल संक्रमण (गला, कान, छाती, दाँत)", ["Mox", "Novamox", "Amoxil"], "Complete the course; tell the doctor about penicillin allergy."),
    ("Amoxicillin + Clavulanic acid", "Penicillin antibiotic combination", "Bacterial infections", "बैक्टीरियल संक्रमण", ["Augmentin", "Clavam", "Moxikind CV", "Moxclav"], "Take with food; complete the course."),
    ("Azithromycin", "Macrolide antibiotic", "Respiratory, throat and skin infections, typhoid", "साँस, गले, त्वचा के संक्रमण, टाइफाइड", ["Azithral", "Azee", "Zithromax", "Aziwok"], "Usually once daily; complete the course."),
    ("Cefixime", "Cephalosporin antibiotic", "Typhoid, urinary and respiratory infections", "टाइफाइड, पेशाब और साँस के संक्रमण", ["Taxim-O", "Zifi", "Cefolac", "Mahacef"], "Complete the course."),
    ("Cefuroxime", "Cephalosporin antibiotic", "Bacterial infections", "बैक्टीरियल संक्रमण", ["Ceftum", "Zocef"], "Take after food; complete the course."),
    ("Cefpodoxime", "Cephalosporin antibiotic", "Respiratory and urinary infections", "साँस और पेशाब के संक्रमण", ["Cepodem", "Monocef-O"], "Complete the course."),
    ("Ciprofloxacin", "Fluoroquinolone antibiotic", "Urinary and gut infections", "पेशाब और पेट के संक्रमण", ["Ciplox", "Cifran"], "Avoid in children and pregnancy unless advised; may affect tendons."),
    ("Ofloxacin", "Fluoroquinolone antibiotic", "Urinary, gut and typhoid infections", "पेशाब, पेट और टाइफाइड संक्रमण", ["Zanocin", "Oflox"], "Complete the course."),
    ("Levofloxacin", "Fluoroquinolone antibiotic", "Chest and urinary infections", "छाती और पेशाब के संक्रमण", ["Levoflox", "Glevo", "Tavanic"], "May affect tendons and blood sugar."),
    ("Metronidazole", "Antibiotic / antiprotozoal", "Amoebic dysentery, gut and dental infections", "अमीबिक पेचिश, पेट और दाँत के संक्रमण", ["Flagyl", "Metrogyl"], "Strictly avoid alcohol; metallic taste is common."),
    ("Ornidazole", "Antiprotozoal", "Amoebic and giardia infections", "अमीबा और जियार्डिया संक्रमण", ["Ornof", "Giro"], "Avoid alcohol."),
    ("Ofloxacin + Ornidazole", "Antibiotic combination", "Diarrhoea and dysentery of mixed cause", "मिश्रित कारण के दस्त और पेचिश", ["O2", "Oflox OZ", "Zenflox OZ"], "Avoid alcohol; prescription only."),
    ("Doxycycline", "Tetracycline antibiotic", "Acne, chest infections, scrub typhus", "मुहाँसे, छाती के संक्रमण, स्क्रब टाइफस", ["Doxy-1", "Doxt", "Microdox"], "Take with water, stay upright 30 min; avoid in children and pregnancy."),
    ("Nitrofurantoin", "Urinary antibiotic", "Urinary tract infection", "मूत्र मार्ग संक्रमण", ["Martifur", "Niftran"], "Take with food; urine may turn darker."),
    ("Fluconazole", "Antifungal", "Fungal and yeast infections", "फंगल और यीस्ट संक्रमण", ["Forcan", "Zocon", "Flucos"], "May interact with other medicines."),
    ("Itraconazole", "Antifungal", "Skin fungal infections (ringworm)", "त्वचा के फंगल संक्रमण (दाद)", ["Itrasys", "Canditral", "Sporanox"], "Take with food; complete the course."),
    ("Terbinafine", "Antifungal", "Ringworm and nail fungus", "दाद और नाखून का फंगस", ["Terbicip", "Lamisil"], "Complete the advised duration."),
    ("Clotrimazole", "Antifungal cream", "Fungal skin infections", "त्वचा के फंगल संक्रमण", ["Candid", "Canesten", "Clocip"], "Apply for the full duration even after itching stops."),
    ("Luliconazole", "Antifungal cream", "Ringworm, jock itch", "दाद, जांघ का फंगस", ["Lulifin", "Luliconz"], "Apply for the full duration."),
    ("Albendazole", "Anthelmintic", "Intestinal worms", "पेट के कीड़े", ["Zentel", "Bandy", "Albenda"], "Often a single dose; avoid in pregnancy."),
    ("Ivermectin", "Antiparasitic", "Scabies, worm infections", "खुजली (स्केबीज़), कीड़े", ["Ivecop", "Scabover"], "Use only as prescribed."),
    ("Permethrin", "Topical antiparasitic", "Scabies and lice", "स्केबीज़ और जूँ", ["Permite", "Scaboma"], "Apply neck down, wash after 8–12 hours; treat family members."),
    ("Artemether + Lumefantrine", "Antimalarial", "Malaria (falciparum)", "मलेरिया (फाल्सीपेरम)", ["Coartem", "Lumerax", "Falcigo"], "Take with fatty food; complete all doses."),
    ("Chloroquine", "Antimalarial", "Malaria (vivax)", "मलेरिया (वाइवैक्स)", ["Lariago", "Resochin"], "Take after food; complete the course."),
    ("Primaquine", "Antimalarial", "Prevents relapse of vivax malaria", "वाइवैक्स मलेरिया की वापसी रोकना", ["Primaquine", "Malirid"], "G6PD test may be needed first."),
    ("Isoniazid", "Anti-TB", "Tuberculosis", "टीबी", ["Isokin", "Isonex"], "Part of TB regimen; never stop midway."),
    ("Rifampicin", "Anti-TB", "Tuberculosis", "टीबी", ["R-Cin", "Rcinex"], "Turns urine orange-red (harmless); reduces effect of birth control pills."),
    ("Metformin", "Biguanide antidiabetic", "Type 2 diabetes", "टाइप 2 डायबिटीज़", ["Glycomet", "Glyciphage", "Obimet", "Gluconorm"], "Take with or after food; stomach upset is common initially."),
    ("Glimepiride", "Sulfonylurea antidiabetic", "Type 2 diabetes", "टाइप 2 डायबिटीज़", ["Amaryl", "Glimy", "Glimisave"], "Can cause low sugar — do not skip meals."),
    ("Gliclazide", "Sulfonylurea antidiabetic", "Type 2 diabetes", "टाइप 2 डायबिटीज़", ["Diamicron", "Reclide", "Glizid"], "Can cause low sugar — do not skip meals."),
    ("Glimepiride + Metformin", "Antidiabetic combination", "Type 2 diabetes", "टाइप 2 डायबिटीज़", ["Glycomet GP", "Gemer", "Glimisave M"], "Can cause low sugar; take with food."),
    ("Sitagliptin", "DPP-4 inhibitor", "Type 2 diabetes", "टाइप 2 डायबिटीज़", ["Januvia", "Istavel", "Zita"], "Low risk of low sugar on its own."),
    ("Vildagliptin", "DPP-4 inhibitor", "Type 2 diabetes", "टाइप 2 डायबिटीज़", ["Galvus", "Jalra", "Zomelis"], "Liver tests may be advised."),
    ("Teneligliptin", "DPP-4 inhibitor", "Type 2 diabetes", "टाइप 2 डायबिटीज़", ["Tenepride", "Teneza", "Ziten"], "Take as prescribed."),
    ("Dapagliflozin", "SGLT2 inhibitor", "Type 2 diabetes, heart failure, kidney disease", "टाइप 2 डायबिटीज़, हार्ट फेल्योर, किडनी रोग", ["Forxiga", "Dapanorm", "Oxra"], "Drink enough water; maintain genital hygiene."),
    ("Empagliflozin", "SGLT2 inhibitor", "Type 2 diabetes, heart failure", "टाइप 2 डायबिटीज़, हार्ट फेल्योर", ["Jardiance", "Gibtulio"], "Drink enough water."),
    ("Voglibose", "Alpha-glucosidase inhibitor", "Controls sugar after meals", "खाने के बाद शुगर नियंत्रण", ["Volix", "Vogli", "Voglinorm"], "Take just before meals; gas is common."),
    ("Insulin Glargine", "Long-acting insulin", "Diabetes", "डायबिटीज़", ["Lantus", "Basalog", "Glaritus"], "Injection; check sugar regularly; know signs of low sugar."),
    ("Amlodipine", "Calcium channel blocker", "High blood pressure, angina", "हाई BP, एनजाइना", ["Amlong", "Amlokind", "Stamlo", "Amlopres"], "May cause ankle swelling."),
    ("Telmisartan", "ARB antihypertensive", "High blood pressure", "हाई BP", ["Telma", "Telmikind", "Telsartan"], "Check kidney function and potassium periodically."),
    ("Telmisartan + Hydrochlorothiazide", "Antihypertensive combination", "High blood pressure", "हाई BP", ["Telma H", "Telmikind H"], "May increase urination."),
    ("Telmisartan + Amlodipine", "Antihypertensive combination", "High blood pressure", "हाई BP", ["Telma AM", "Telmikind AM"], "May cause ankle swelling."),
    ("Losartan", "ARB antihypertensive", "High blood pressure, kidney protection in diabetes", "हाई BP, डायबिटीज़ में किडनी सुरक्षा", ["Losar", "Repace", "Losacar"], "Avoid in pregnancy."),
    ("Olmesartan", "ARB antihypertensive", "High blood pressure", "हाई BP", ["Olmezest", "Olmat", "Benitec"], "Avoid in pregnancy."),
    ("Ramipril", "ACE inhibitor", "High BP, heart failure", "हाई BP, हार्ट फेल्योर", ["Cardace", "Ramistar"], "Dry cough is a known side effect."),
    ("Enalapril", "ACE inhibitor", "High BP, heart failure", "हाई BP, हार्ट फेल्योर", ["Envas", "Enam"], "Dry cough is a known side effect."),
    ("Metoprolol", "Beta blocker", "High BP, angina, heart rate control", "हाई BP, एनजाइना, धड़कन नियंत्रण", ["Metolar", "Betaloc", "Starpress", "Met XL"], "Do not stop suddenly."),
    ("Atenolol", "Beta blocker", "High BP, angina", "हाई BP, एनजाइना", ["Aten", "Tenormin"], "Do not stop suddenly."),
    ("Bisoprolol", "Beta blocker", "High BP, heart failure", "हाई BP, हार्ट फेल्योर", ["Concor", "Corbis"], "Do not stop suddenly."),
    ("Propranolol", "Beta blocker", "Migraine prevention, tremor, anxiety symptoms, BP", "माइग्रेन से बचाव, कंपन, घबराहट, BP", ["Ciplar", "Inderal"], "Avoid in asthma; do not stop suddenly."),
    ("Hydrochlorothiazide", "Diuretic", "High BP, swelling", "हाई BP, सूजन", ["Aquazide", "Hydrazide"], "Increases urination."),
    ("Furosemide", "Loop diuretic", "Swelling due to heart, kidney or liver disease", "हृदय, किडनी या लिवर रोग में सूजन", ["Lasix", "Frusenex"], "Increases urination; may lower potassium."),
    ("Spironolactone", "Potassium-sparing diuretic", "Heart failure, liver swelling", "हार्ट फेल्योर, लिवर में सूजन", ["Aldactone", "Spiractin"], "Potassium may rise; regular blood tests."),
    ("Torsemide", "Loop diuretic", "Swelling, BP", "सूजन, BP", ["Dytor", "Tide"], "Increases urination."),
    ("Atorvastatin", "Statin", "High cholesterol, heart attack prevention", "हाई कोलेस्ट्रॉल, हार्ट अटैक से बचाव", ["Atorva", "Lipitor", "Storvas", "Atocor"], "Report unexplained muscle pain."),
    ("Rosuvastatin", "Statin", "High cholesterol", "हाई कोलेस्ट्रॉल", ["Rosuvas", "Crestor", "Rozavel", "Rozat"], "Report unexplained muscle pain."),
    ("Clopidogrel", "Antiplatelet", "After heart attack or stent; stroke prevention", "हार्ट अटैक/स्टेंट के बाद; स्ट्रोक से बचाव", ["Clopilet", "Plavix", "Deplatt"], "Increases bleeding risk; do not stop without cardiologist advice."),
    ("Aspirin + Clopidogrel", "Dual antiplatelet", "After heart attack or stent", "हार्ट अटैक/स्टेंट के बाद", ["Ecosprin AV", "Clopitab A", "Deplatt A"], "Bleeding risk; do not stop on your own."),
    ("Isosorbide mononitrate", "Nitrate", "Angina prevention", "एनजाइना से बचाव", ["Monotrate", "Ismo"], "Headache is common; avoid with sildenafil."),
    ("Warfarin", "Anticoagulant", "Prevents blood clots", "खून के थक्के रोकना", ["Warf", "Uniwarfin"], "Needs regular INR tests; many food and drug interactions."),
    ("Levothyroxine", "Thyroid hormone", "Hypothyroidism", "हाइपोथायरॉइडिज़्म", ["Thyronorm", "Eltroxin", "Thyrox"], "Take empty stomach in the morning, 30–60 min before food."),
    ("Carbimazole", "Antithyroid", "Hyperthyroidism", "हाइपरथायरॉइडिज़्म", ["Neo-Mercazole", "Thyrocab"], "Report sore throat or fever promptly."),
    ("Pantoprazole", "Proton pump inhibitor", "Acidity, GERD, ulcers", "एसिडिटी, GERD, अल्सर", ["Pan", "Pantocid", "Pantop", "Pan 40"], "Take 30 minutes before breakfast."),
    ("Pantoprazole + Domperidone", "PPI + prokinetic", "Acidity with bloating or nausea", "गैस/मतली के साथ एसिडिटी", ["Pan D", "Pantocid DSR", "Pantop D"], "Take before breakfast."),
    ("Omeprazole", "Proton pump inhibitor", "Acidity, GERD, ulcers", "एसिडिटी, GERD, अल्सर", ["Omez", "Ocid", "Prilosec"], "Take before meals."),
    ("Rabeprazole", "Proton pump inhibitor", "Acidity, GERD", "एसिडिटी, GERD", ["Rablet", "Razo", "Rabicip"], "Take before breakfast."),
    ("Rabeprazole + Domperidone", "PPI + prokinetic", "Acidity with bloating", "गैस के साथ एसिडिटी", ["Razo D", "Rablet D", "Rabicip D"], "Take before breakfast."),
    ("Esomeprazole", "Proton pump inhibitor", "Acidity, GERD", "एसिडिटी, GERD", ["Nexpro", "Esoz", "Raciper"], "Take before meals."),
    ("Ranitidine", "H2 blocker", "Acidity (largely replaced by famotidine/PPIs)", "एसिडिटी", ["Rantac", "Aciloc", "Zinetac"], "Many brands withdrawn; ask your doctor for alternatives."),
    ("Famotidine", "H2 blocker", "Acidity, ulcers", "एसिडिटी, अल्सर", ["Famocid", "Topcid"], "Take as prescribed."),
    ("Domperidone", "Prokinetic / antiemetic", "Nausea, vomiting, bloating", "मतली, उल्टी, पेट फूलना", ["Domstal", "Vomistop"], "Short-term use; heart rhythm caution."),
    ("Ondansetron", "Antiemetic", "Nausea and vomiting", "मतली और उल्टी", ["Emeset", "Ondem", "Vomikind"], "May cause constipation or headache."),
    ("Antacid (Magnesium + Aluminium hydroxide)", "Antacid", "Quick relief from acidity", "एसिडिटी में तुरंत राहत", ["Digene", "Gelusil", "Mucaine"], "Keep a 2-hour gap from other medicines."),
    ("Sucralfate", "Ulcer protectant", "Stomach ulcers", "पेट के अल्सर", ["Sucrafil", "Pepsigard"], "Take on empty stomach."),
    ("Loperamide", "Antidiarrhoeal", "Non-bloody diarrhoea in adults", "वयस्कों में बिना खून वाले दस्त", ["Imodium", "Eldoper", "Lopamide"], "Avoid with blood in stool or high fever; not for young children."),
    ("Oral Rehydration Salts", "Rehydration", "Dehydration from diarrhoea or vomiting", "दस्त या उल्टी से पानी की कमी", ["ORS", "Electral", "Enerzal"], "Mix exactly as per pack in clean water."),
    ("Racecadotril", "Antidiarrhoeal", "Acute diarrhoea", "तीव्र दस्त", ["Redotil", "Racigyl"], "Use with ORS."),
    ("Probiotic (Saccharomyces / Lactobacillus)", "Probiotic", "Diarrhoea, antibiotic-associated gut upset", "दस्त, एंटीबायोटिक से पेट खराबी", ["Econorm", "Bifilac", "Sporlac", "Vizylac"], "Generally safe."),
    ("Lactulose", "Osmotic laxative", "Constipation, liver disease", "कब्ज़, लिवर रोग", ["Duphalac", "Looz"], "May cause gas initially."),
    ("Isabgol (Psyllium husk)", "Fibre laxative", "Constipation", "कब्ज़", ["Sat Isabgol", "Fybogel", "Naturolax"], "Take with plenty of water."),
    ("Bisacodyl", "Stimulant laxative", "Constipation", "कब्ज़", ["Dulcolax", "Bisalax"], "Short-term use only."),
    ("Drotaverine", "Antispasmodic", "Stomach cramps, colic", "पेट में मरोड़", ["Drotin", "Doverin"], "Take as prescribed."),
    ("Dicyclomine", "Antispasmodic", "Abdominal cramps, colic", "पेट में मरोड़", ["Cyclopam", "Meftal Spas", "Colimex"], "May cause dry mouth."),
    ("Mefenamic acid", "NSAID painkiller", "Period pain, mild pain", "मासिक धर्म दर्द, हल्का दर्द", ["Meftal", "Ponstan"], "Take after food."),
    ("Ursodeoxycholic acid", "Bile acid", "Gallstones, some liver conditions", "पित्त की पथरी, कुछ लिवर रोग", ["Udiliv", "Ursocol"], "Take with food."),
    ("Cetirizine", "Antihistamine", "Allergy, sneezing, itching, hives", "एलर्जी, छींक, खुजली, पित्ती", ["Cetzine", "Alerid", "Okacet", "Zyrtec"], "May cause drowsiness."),
    ("Levocetirizine", "Antihistamine", "Allergy, runny nose, itching", "एलर्जी, नाक बहना, खुजली", ["Levocet", "Xyzal", "Teczine", "Lecope"], "May cause drowsiness."),
    ("Fexofenadine", "Non-drowsy antihistamine", "Allergy, hives", "एलर्जी, पित्ती", ["Allegra", "Fexova"], "Avoid fruit juice at the same time."),
    ("Montelukast + Levocetirizine", "Anti-allergy combination", "Allergic cold, asthma with allergy", "एलर्जी सर्दी, एलर्जी वाला अस्थमा", ["Montair LC", "Montek LC", "Telekast L"], "Report mood or sleep changes."),
    ("Montelukast", "Leukotriene antagonist", "Asthma and allergy prevention", "अस्थमा और एलर्जी से बचाव", ["Montair", "Montek", "Singulair"], "Report mood or sleep changes."),
    ("Chlorpheniramine", "Antihistamine", "Cold and allergy symptoms", "सर्दी और एलर्जी के लक्षण", ["Piriton", "Cadistin"], "Causes drowsiness; avoid driving."),
    ("Phenylephrine + Paracetamol + Chlorpheniramine", "Cold combination", "Cold, blocked nose, fever", "सर्दी, नाक बंद, बुखार", ["Sinarest", "D Cold Total", "Coldact", "Wikoryl"], "Causes drowsiness; avoid in high BP unless advised."),
    ("Dextromethorphan", "Cough suppressant", "Dry cough", "सूखी खाँसी", ["Benadryl DR", "Corex DX", "Ascoril D"], "Not for children under 4; avoid with other sedatives."),
    ("Ambroxol", "Mucolytic", "Cough with mucus", "बलगम वाली खाँसी", ["Mucolite", "Ambrodil", "Mucosolvan"], "Drink plenty of water."),
    ("Guaifenesin + Terbutaline + Bromhexine", "Expectorant combination", "Productive cough with wheeze", "घरघराहट के साथ बलगम वाली खाँसी", ["Ascoril", "Ascoril LS", "Grilinctus"], "May cause tremor or palpitations."),
    ("Salbutamol", "Bronchodilator (reliever)", "Asthma and wheezing relief", "अस्थमा और घरघराहट में राहत", ["Asthalin", "Ventolin", "Levolin"], "Seek care if needed more often than usual."),
    ("Budesonide + Formoterol", "Inhaled steroid + LABA (controller)", "Asthma and COPD control", "अस्थमा और COPD नियंत्रण", ["Foracort", "Symbicort", "Budamate"], "Rinse mouth after use."),
    ("Fluticasone + Salmeterol", "Inhaled steroid + LABA", "Asthma and COPD control", "अस्थमा और COPD नियंत्रण", ["Seroflo", "Seretide", "Esiflo"], "Rinse mouth after use."),
    ("Budesonide", "Inhaled steroid", "Asthma control, nebulisation", "अस्थमा नियंत्रण, नेबुलाइज़ेशन", ["Budecort", "Pulmicort"], "Rinse mouth after use."),
    ("Tiotropium", "Long-acting anticholinergic", "COPD", "COPD", ["Tiova", "Spiriva"], "Use once daily as prescribed."),
    ("Doxofylline", "Bronchodilator", "Asthma and COPD", "अस्थमा और COPD", ["Doxolin", "Doxobid", "Synasma"], "May cause palpitations."),
    ("Prednisolone", "Corticosteroid", "Inflammation, allergy, asthma attacks", "सूजन, एलर्जी, अस्थमा अटैक", ["Wysolone", "Omnacortil"], "Do not stop suddenly after long use; raises sugar."),
    ("Methylprednisolone", "Corticosteroid", "Severe inflammation and allergy", "गंभीर सूजन और एलर्जी", ["Medrol", "Depo-Medrol"], "Raises sugar; take after food."),
    ("Dexamethasone", "Corticosteroid", "Severe inflammation, allergy", "गंभीर सूजन, एलर्जी", ["Decdan", "Dexona"], "Prescription only; raises sugar."),
    ("Hydroxychloroquine", "DMARD", "Rheumatoid arthritis, lupus", "रूमेटॉइड आर्थराइटिस, ल्यूपस", ["HCQS", "Plaquenil"], "Yearly eye check-up."),
    ("Methotrexate", "DMARD", "Rheumatoid arthritis, psoriasis", "रूमेटॉइड आर्थराइटिस, सोरायसिस", ["Folitrax", "Imutrex"], "Usually ONCE A WEEK — never daily; regular blood tests."),
    ("Folic acid", "Vitamin", "Anemia, pregnancy, with methotrexate", "एनीमिया, गर्भावस्था, मेथोट्रेक्सेट के साथ", ["Folvite", "Folinext"], "Generally safe."),
    ("Ferrous sulphate / Iron", "Iron supplement", "Iron-deficiency anemia", "आयरन की कमी से एनीमिया", ["Livogen", "Fefol", "Autrin", "Orofer", "Dexorange"], "Stools may turn black; take with vitamin C, not with tea or milk."),
    ("Calcium + Vitamin D3", "Supplement", "Bone health, calcium deficiency", "हड्डियों का स्वास्थ्य, कैल्शियम की कमी", ["Shelcal", "Calcimax", "Ccm", "Gemcal"], "Keep a gap from iron and thyroid tablets."),
    ("Cholecalciferol (Vitamin D3)", "Vitamin", "Vitamin D deficiency", "विटामिन D की कमी", ["Uprise D3", "Calcirol", "D-Rise", "Tayo"], "Often weekly or monthly dosing — follow prescription exactly."),
    ("Methylcobalamin (Vitamin B12)", "Vitamin", "B12 deficiency, nerve tingling", "B12 की कमी, नसों में झुनझुनी", ["Nurokind", "Mecobalamin", "Methycobal", "Neurobion"], "Generally safe."),
    ("Multivitamin", "Supplement", "Nutritional support", "पोषण सहायता", ["Becosules", "Supradyn", "Zincovit", "A to Z", "Revital"], "Not a substitute for a balanced diet."),
    ("Zinc", "Mineral supplement", "Diarrhoea in children, immunity", "बच्चों में दस्त, रोग प्रतिरोधक क्षमता", ["Zinconia", "Zinc DT", "Z&D"], "Take as advised."),
    ("Pregabalin", "Neuropathic pain agent", "Nerve pain, diabetic neuropathy", "नसों का दर्द, डायबिटिक न्यूरोपैथी", ["Pregeb", "Lyrica", "Pregalin"], "Causes drowsiness and dizziness."),
    ("Gabapentin", "Neuropathic pain agent", "Nerve pain, seizures", "नसों का दर्द, दौरे", ["Gabapin", "Neurontin"], "Causes drowsiness."),
    ("Amitriptyline", "Tricyclic antidepressant", "Nerve pain, migraine prevention, depression", "नसों का दर्द, माइग्रेन से बचाव, अवसाद", ["Tryptomer", "Amitone"], "Causes drowsiness; take at night."),
    ("Sumatriptan", "Triptan", "Migraine attack", "माइग्रेन का दौरा", ["Suminat", "Imitrex"], "Not for heart disease patients."),
    ("Flunarizine", "Calcium channel blocker", "Migraine prevention, vertigo", "माइग्रेन से बचाव, चक्कर", ["Sibelium", "Flunarin", "Vertigon"], "May cause drowsiness or weight gain."),
    ("Betahistine", "Anti-vertigo", "Vertigo, Meniere's disease", "चक्कर, मेनियर रोग", ["Vertin", "Betaserc"], "Take with food."),
    ("Cinnarizine", "Antihistamine / anti-vertigo", "Vertigo, motion sickness", "चक्कर, यात्रा में उल्टी", ["Stugeron", "Vertigon"], "Causes drowsiness."),
    ("Escitalopram", "SSRI antidepressant", "Depression, anxiety", "अवसाद, चिंता", ["Nexito", "Cipralex", "Stalopam"], "Takes 2–4 weeks to work; do not stop suddenly."),
    ("Sertraline", "SSRI antidepressant", "Depression, anxiety, OCD", "अवसाद, चिंता, OCD", ["Serta", "Zoloft", "Daxid"], "Do not stop suddenly."),
    ("Alprazolam", "Benzodiazepine", "Anxiety (short-term)", "चिंता (थोड़े समय)", ["Alprax", "Restyl", "Trika"], "Habit-forming; avoid alcohol and driving."),
    ("Clonazepam", "Benzodiazepine", "Seizures, panic disorder", "दौरे, पैनिक डिसऑर्डर", ["Clonotril", "Rivotril", "Lonazep"], "Habit-forming; do not stop suddenly."),
    ("Zolpidem", "Sedative-hypnotic", "Short-term insomnia", "थोड़े समय की अनिद्रा", ["Zolfresh", "Stilnoct"], "Habit-forming; take only at bedtime."),
    ("Levetiracetam", "Antiepileptic", "Seizures / epilepsy", "दौरे / मिर्गी", ["Levipil", "Keppra", "Levroxa"], "Never stop suddenly."),
    ("Sodium valproate", "Antiepileptic", "Seizures, bipolar disorder", "दौरे, बाइपोलर", ["Valparin", "Encorate"], "Avoid in pregnancy unless advised; liver tests."),
    ("Phenytoin", "Antiepileptic", "Seizures", "दौरे", ["Eptoin", "Dilantin"], "Regular blood levels may be checked."),
    ("Tamsulosin", "Alpha blocker", "Enlarged prostate, kidney stone passage", "बढ़ा प्रोस्टेट, पथरी निकालने में", ["Urimax", "Veltam", "Contiflo"], "May cause dizziness on standing."),
    ("Potassium citrate", "Urinary alkaliniser", "Kidney stones, burning urination", "पथरी, पेशाब में जलन", ["Alkasol", "Cital", "Urikind-KM"], "Dilute in water as directed."),
    ("Sildenafil", "PDE5 inhibitor", "Erectile dysfunction, pulmonary hypertension", "स्तंभन दोष, फेफड़ों का उच्च रक्तचाप", ["Penegra", "Viagra", "Manforce"], "Never with nitrates (heart medicines)."),
    ("Mupirocin", "Topical antibiotic", "Skin infections (impetigo, infected wounds)", "त्वचा संक्रमण", ["T-Bact", "Mupi", "Bactroban"], "Apply thin layer as advised."),
    ("Fusidic acid", "Topical antibiotic", "Skin infections", "त्वचा संक्रमण", ["Fucidin", "Fusiderm"], "Apply as advised."),
    ("Silver sulfadiazine", "Topical antibacterial", "Burns", "जलना", ["Silverex", "Burnheal"], "For burns as advised."),
    ("Clobetasol", "Very potent topical steroid", "Psoriasis, severe eczema", "सोरायसिस, गंभीर एक्ज़िमा", ["Tenovate", "Clop", "Dermovate"], "Never on face or for fungal infection; short courses only."),
    ("Betamethasone", "Topical steroid", "Eczema, dermatitis", "एक्ज़िमा, डर्मेटाइटिस", ["Betnovate", "Betagel"], "Do not use for ringworm; short courses only."),
    ("Mometasone", "Topical steroid", "Eczema, dermatitis", "एक्ज़िमा, डर्मेटाइटिस", ["Momate", "Elocon"], "Short courses only."),
    ("Calamine", "Soothing lotion", "Itching, rashes, sunburn", "खुजली, चकत्ते, धूप से जलन", ["Lacto Calamine", "Calosoft"], "External use."),
    ("Adapalene", "Topical retinoid", "Acne", "मुहाँसे", ["Adaferin", "Deriva"], "Apply at night; use sunscreen; avoid in pregnancy."),
    ("Clindamycin gel", "Topical antibiotic", "Acne", "मुहाँसे", ["Clindac A", "Faceclin"], "Apply thin layer."),
    ("Benzoyl peroxide", "Topical antibacterial", "Acne", "मुहाँसे", ["Persol", "Benzac AC"], "Can bleach fabric; may dry skin."),
    ("Ketoconazole", "Antifungal shampoo / cream", "Dandruff, fungal infections", "रूसी, फंगल संक्रमण", ["Nizral", "Ketostar"], "External use."),
    ("Minoxidil", "Topical hair regrowth", "Hair loss", "बाल झड़ना", ["Mintop", "Tugain"], "Results take months; shedding may increase initially."),
    ("Oseltamivir", "Antiviral", "Influenza", "इन्फ्लुएंज़ा", ["Fluvir", "Antiflu", "Tamiflu"], "Works best when started within 48 hours."),
    ("Acyclovir", "Antiviral", "Chickenpox, shingles, herpes", "चिकनपॉक्स, दाद (शिंगल्स), हर्पीज़", ["Zovirax", "Acivir", "Herpex"], "Drink plenty of water."),
    ("Valacyclovir", "Antiviral", "Shingles, herpes", "शिंगल्स, हर्पीज़", ["Valcivir", "Valtrex"], "Drink plenty of water."),
    ("Tenofovir", "Antiviral", "Hepatitis B, HIV", "हेपेटाइटिस B, HIV", ["Tenvir", "Viread", "Tentide"], "Do not stop without specialist advice."),
    ("Norethisterone", "Progestin", "Period problems, delaying periods", "मासिक धर्म की समस्या, पीरियड टालना", ["Primolut-N", "Regestrone"], "Prescription only."),
    ("Tranexamic acid", "Antifibrinolytic", "Heavy menstrual bleeding", "मासिक धर्म में ज़्यादा खून", ["Pause", "Trapic"], "Avoid with history of clots."),
    ("Progesterone", "Hormone", "Pregnancy support, menstrual problems", "गर्भावस्था सहायता, मासिक धर्म", ["Susten", "Duphaston", "Gestofit"], "Use only as prescribed."),
    ("Clomiphene", "Ovulation inducer", "Infertility", "बांझपन", ["Fertyl", "Siphene"], "Specialist supervision needed."),
]


I18N_DIR = Path(__file__).resolve().parents[1] / "data" / "i18n" / "medicines"


def merge_translations(meds: list[dict]) -> dict[str, int]:
    """Add use_<lang> / caution_<lang> from training/data/i18n/medicines/<lang>.json (machine-translated, needs native
    review). Medicine names, brands and numbers are never translated. Fields already in this script (use_hi) are kept."""
    added: dict[str, int] = {}
    for f in sorted(I18N_DIR.glob("*.json")):
        lang = f.stem
        if lang == "en":
            continue
        tr = json.loads(f.read_text(encoding="utf-8"))
        for m in meds:
            t = tr.get(m["generic"], {})
            for field in ("use", "caution"):
                key, val = f"{field}_{lang}", t.get(field)
                if key not in m and isinstance(val, str) and val.strip():
                    m[key] = val
                    added[lang] = added.get(lang, 0) + 1
    return added


def main():
    out = []
    for g, cls, ue, uh, brands, caution in M:
        out.append(dict(generic=g, drug_class=cls, use_en=ue, use_hi=uh, brands=brands, caution_en=caution))
    added = merge_translations(out)
    p = Path(__file__).resolve().parents[2] / "backend" / "knowledge" / "medicines.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {len(out)} medicines ({sum(len(x['brands']) for x in out)} brand names) -> {p}")
    print("Translated fields merged:", ", ".join(f"{k} {v}" for k, v in sorted(added.items())) or "none")


if __name__ == "__main__":
    main()
