"""District-level offices of ministries and departments.

data/research/units/lists/*.jsonl  one line per office, copied from the parent body's own official list
data/research/units/read/*.jsonl   the same offices (same key), read on their own website
An office is "live" only when its own site was read; otherwise it is "listed" with the parent's list as source.
"""
import glob, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
UNITS = os.path.join(os.path.dirname(HERE), "data", "research", "units")
DEV = str.maketrans("०१२३४५६७८९", "0123456789")
READ_DAY = "2026-12-29"
OLDEST = "2026-12-22"  # an older stored copy of a page does not count as read

# group: (English, Nepali, one line about it, words people search with, kinds on the parents' lists that belong to it)
G = [
    ("Customs Office", "भन्सार कार्यालय", "Customs offices at the borders, airports and dry port, from the Department of Customs.", "customs bhansar भन्सार", []),
    ("Inland Revenue Office", "आन्तरिक राजस्व कार्यालय", "Tax and taxpayer service offices, from the Inland Revenue Department. Each has a page of its own on the department's site.",
     "inland revenue tax taxpayer service kar iro tso pan vat आन्तरिक राजस्व करदाता सेवा कर", ["Large Taxpayers Office", "Medium Level Taxpayers Office"]),
    ("District Treasury and Controller Office", "कोष तथा लेखा नियन्त्रक कार्यालय", "They pay out government money in each district, from the Financial Comptroller General Office.", "treasury dtco kolenika कोलेनिका कोष लेखा", []),
    ("Office under the Financial Comptroller General Office", "महालेखा नियन्त्रक कार्यालय मातहतको कार्यालय", "", "fcgo pension निवृत्तभरण", []),
    ("Land Administration Office", "भूमि प्रशासन कार्यालय", "Land ownership, sale and transfer. Many people still call them land revenue offices (मालपोत).", "land revenue malpot lalpurja मालपोत भूमिसुधार जग्गा लालपुर्जा", ["Land Revenue Office"]),
    ("Survey Office", "नापी कार्यालय", "Land measurement and maps, from the Survey Department.", "survey napi नापी नक्सा कित्ता", []),
    ("Transport Management Office", "यातायात व्यवस्था कार्यालय", "Driving licences and vehicle registration, run by the provinces.", "transport driving licence license bluebook vehicle yatayat सवारी चालक अनुमतिपत्र लाइसेन्स यातायात", []),
    ("District Court", "जिल्ला अदालत", "The 77 district courts. The names and addresses come from the courts' own pages on the Supreme Court's site.", "court adalat अदालत मुद्दा", []),
    ("High Court", "उच्च अदालत", "The seven high courts and their benches.", "high court bench uchcha adalat अदालत इजलास", ["High Court Bench"]),
    ("Special court or tribunal", "विशेष अदालत तथा न्यायाधिकरण", "", "special court tribunal अदालत न्यायाधिकरण", ["Special Court", "Administrative Court", "Debt Recovery Appellate Tribunal", "Labour Court", "Foreign Employment Tribunal", "Revenue Tribunal"]),
    ("Government Attorney Office", "सरकारी वकील कार्यालय", "District, high and special government attorney offices, from the Office of the Attorney General, and the provinces' chief attorneys.", "attorney sarkari wakil सरकारी वकिल न्यायाधिवक्ता",
     ["District Government Attorney Office", "High Government Attorney Office", "Special Government Attorney Office", "Office of the Chief Attorney (province)"]),
    ("Police Office", "प्रहरी कार्यालय", "District, province and valley police offices, from Nepal Police. In an emergency dial 100.", "police prahari प्रहरी",
     ["District Police Office", "Province Police Office", "District Police Range", "Police Circle", "Kathmandu Valley Police Office"]),
    ("Traffic Police Office", "ट्राफिक प्रहरी कार्यालय", "District traffic police offices, from Nepal Police.", "traffic police ट्राफिक प्रहरी", ["District Traffic Police Office", "District Traffic Police Range", "Kathmandu Valley Traffic Police Office"]),
    ("Prison Office", "कारागार कार्यालय", "From the Department of Prison Management.", "prison jail karagar कारागार जेल", []),
    ("Immigration Office", "अध्यागमन कार्यालय", "Visas and entry points, from the Department of Immigration.", "immigration visa adhyagaman अध्यागमन भिसा", []),
    ("Post Office", "हुलाक कार्यालय", "The general post office, postal directorates and district post offices, from the Department of Postal Services.", "post postal hulak हुलाक चिठी", ["District Post Office", "Postal Directorate", "General Post Office"]),
    ("Election Office", "निर्वाचन कार्यालय", "Voter lists and voter cards, from the Election Commission.", "election voter matdata nirwachan निर्वाचन मतदाता", ["District Election Office", "Province Election Office"]),
    ("Health Office", "स्वास्थ्य कार्यालय", "District health offices and the provinces' health bodies, from the provincial health ministries.", "health office swasthya स्वास्थ्य",
     ["District Health Office", "Provincial Health Training Centre", "Provincial Health Supply Management Centre", "Provincial Health Directorate", "Provincial Public Health Laboratory", "Provincial Health Centre"]),
    ("Hospital", "अस्पताल", "Government hospitals, from the lists of the health ministries.", "hospital aspatal अस्पताल", ["Federal Hospital"]),
    ("Ayurveda hospital or health centre", "आयुर्वेद चिकित्सालय तथा स्वास्थ्य केन्द्र", "From the provincial health ministries.", "ayurveda आयुर्वेद", ["Ayurveda Hospital", "Ayurveda Health Centre"]),
    ("Electricity Office", "विद्युत प्राधिकरण कार्यालय", "Distribution centres and provincial offices of the Nepal Electricity Authority.", "electricity nea bijuli light विद्युत प्राधिकरण बिजुली बत्ती", ["Nepal Electricity Authority distribution centre", "Nepal Electricity Authority provincial office"]),
    ("Nepal Telecom Office", "नेपाल टेलिकम कार्यालय", "From Nepal Telecom.", "telecom ntc namaste phone internet टेलिकम दूरसञ्चार", ["Nepal Telecom office", "Nepal Telecom provincial directorate"]),
    ("Road Office", "सडक कार्यालय", "Road divisions, supervision offices, heavy equipment divisions and mechanical offices, from the Department of Roads.", "road sadak सडक", ["Road Division Office", "Heavy Equipment Division", "Mechanical Office", "Federal Road Supervision and Monitoring Office"]),
    ("Water Supply and Sewerage Office", "खानेपानी तथा ढल व्यवस्थापन कार्यालय", "From the Department of Water Supply and Sewerage Management.", "water khanepani खानेपानी ढल", ["Water Supply and Sewerage Management Office"]),
    ("Urban Development Office", "शहरी विकास तथा भवन कार्यालय", "From the Department of Urban Development and Building Construction.", "urban building शहरी विकास भवन", ["Project Urban Development and Building Construction Office", "Federal Urban Development and Building Construction Office", "Urban Development and Building Office"]),
    ("Division Forest Office", "डिभिजन वन कार्यालय", "From the provincial forest ministries and directorates. Karnali's list was not found.", "forest ban वन", []),
    ("National park or conservation office", "राष्ट्रिय निकुञ्ज तथा संरक्षण कार्यालय", "From the Department of National Parks and Wildlife Conservation.", "national park nikunja निकुञ्ज आरक्ष संरक्षण", ["National Park Office", "Conservation Area Office", "Wildlife Reserve Office", "Hunting Reserve Office"]),
    ("Agriculture and livestock office", "कृषि तथा पशु सेवा कार्यालय", "Agriculture knowledge centres, veterinary hospitals and plant quarantine offices.", "agriculture krishi veterinary pashu कृषि पशु भेटेरिनरी क्वारेन्टाइन",
     ["Veterinary Hospital and Livestock Service Expert Centre", "Agriculture Knowledge Centre", "Plant Quarantine Office"]),
    ("Food quality office", "खाद्य प्रविधि तथा गुण नियन्त्रण कार्यालय", "From the Department of Food Technology and Quality Control.", "food quality khadya खाद्य गुणस्तर",
     ["Food Technology and Quality Control Division Office", "Food Import Export Quality Certification Office", "Food Technology and Quality Control Office"]),
    ("Industry and commerce office", "उद्योग तथा वाणिज्य कार्यालय", "Cottage and small industry offices, integrated service offices, commerce and consumer protection offices and company registrar branches.", "industry gharelu company consumer घरेलु उद्योग वाणिज्य उपभोक्ता कम्पनी",
     ["Cottage and Small Industry Office", "Integrated Service Office (industry and tourism)", "Commerce, Supplies and Consumer Protection Office", "Industry, Commerce and Consumer Protection Directorate", "Company Registrar branch office", "Provincial Industry Department"]),
    ("Statistics Office", "तथ्याङ्क कार्यालय", "From the National Statistics Office.", "statistics census tathyanka तथ्याङ्क जनगणना", ["Statistics Coordination Office"]),
    ("Regional office of a national body", "राष्ट्रिय निकायको क्षेत्रीय कार्यालय", "Offices outside Kathmandu of the Public Service Commission, the CIAA, the Human Rights Commission, Nepal Rastra Bank and the Social Security Fund.",
     "lok sewa ciaa akhtiyar human rights rastra bank ssf लोक सेवा अख्तियार मानव अधिकार राष्ट्र बैंक सामाजिक सुरक्षा",
     ["Public Service Commission office", "National Human Rights Commission office", "CIAA office", "Nepal Rastra Bank provincial office", "Social Security Fund branch or contact office"]),
]
KIND_NE = {g[0]: g[1] for g in G}
KIND_NOTE = {g[0]: g[2] for g in G if g[2]}
GROUP_OF = {k: g[0] for g in G for k in g[4]}
SEARCH = {g[0]: g[3] for g in G}
# names only on the lists, or on notices years old: left out until an official page shows that they are at work and where
LEAVE_OUT = {"crt-labour", "crt-foreign-employment", "crt-revenue-kathmandu", "crt-revenue-biratnagar",
             "lro-rukum"}  # the department names both Rukum and Rukum West; Rukum East has its own row
NAME_EN = {
    "crt-special": "Special Court", "crt-administrative": "Administrative Court", "crt-debt-appellate": "Debt Recovery Appellate Tribunal",
    "pol-kathmandu-valley": "Kathmandu Valley Police Office", "pol-traffic-kathmandu-valley": "Kathmandu Valley Traffic Police Office", "post-general-post-office": "General Post Office, Kathmandu",
    "gao-s-kathmandu": "Special Government Attorney Office, Kathmandu", "udo-kaski": "Urban Development and Building Office, Kaski", "ind-doind-madhesh": "Department of Industry, Madhesh Province",
    "hos-mbahs": "Madan Bhandari Academy of Health Sciences",
    "iro-large-taxpayers": "Large Taxpayers Office", "iro-medium-taxpayers": "Medium Level Taxpayers Office",
    "cus-tia": "Customs Office, Tribhuvan International Airport", "cus-pca": "Customs Post Clearance Audit Office",
    "cus-gautambuddha": "Customs Office, Gautam Buddha International Airport", "cus-pokhara": "Customs Office, Pokhara International Airport",
    "cus-chobhar": "Customs Office, Chobhar Dry Port",
    "fcgo-pension": "Pension Management Office", "fcgo-kumarichowk": "Kumarichowk and Central Recovery Office",
}
# the parent's newer list wins where the office's own page is plainly older: the officer it names already heads another office
KEEP_LISTED_HEAD = {"cus-mustang"}
DISTRICT = {"fcgo-pension": "Kathmandu", "fcgo-kumarichowk": "Kathmandu"}  # from the address on the office's own page
DROP_NAME_EN = {"iro-battisputali", "iro-baglung"}


# Nepali spelling of places for bodies whose lists are in English only (our own rendering, as METHOD says)
PLACE_NE = dict(x.split("=") for x in """illam=इलाम|bhadrapur=भद्रपुर|damak=दमक|dhankuta=धनकुटा|dharan=धरान|biratnagar=विराटनगर|duhabi=दुहबी|itahari=इटहरी|belbari=बेलबारी|anarmani=अनारमनी|rangeli=रंगेली|bhojpur=भोजपुर|khandbari=खाँदबारी|tehrathum=तेह्रथुम|terhathum=तेह्रथुम|taplejung=ताप्लेजुङ|inaruwa=इनरुवा|urlabari=उर्लाबारी|panchthar=पाँचथर|gauradaha=गौरादह|diktel=दिक्तेल|udayapur=उदयपुर|okhaldhunga=ओखलढुङ्गा|dhulabari=धुलाबारी|solukhumbu=सोलुखुम्बु|janakpur=जनकपुर|jaleshwor=जलेश्वर|malangwa=मलङ्गवा|rajbiraj=राजविराज|siraha=सिराहा|lahan=लहान|sakhuwa=सखुवा|lalbandi=लालबन्दी|mirchaiya=मिर्चैया|gaushala=गौशाला|kanchanpur=कञ्चनपुर|yadukuha=यदुकुहा|birgunj=वीरगन्ज|gaur=गौर|kalaiya=कलैया|simara=सिमरा|chandranigahpur=चन्द्रनिगाहपुर|pokhariya=पोखरिया|bode-barsaien=बोदेबरसाइन|barahathawa=बरहथवा|dhanusadham=धनुषाधाम|maulapur=मौलापुर|simrangadh=सिम्रौनगढ|hetauda=हेटौंडा|sindhuli=सिन्धुली|palung=पालुङ|bharatpur=भरतपुर|tandi=टाँडी|chanauli=चनौली|kathmandu=काठमाडौं|ratnapark=रत्नपार्क|baneshwor=बानेश्वर|kuleshwor=कुलेश्वर|maharajgunj=महाराजगन्ज|pulchwok=पुल्चोक|lagankhel=लगनखेल|bhaktapur=भक्तपुर|kirtipur=कीर्तिपुर|thimi=ठिमी|jorpati=जोरपाटी|balaju=बालाजु|nuwakot=नुवाकोट|dhading=धादिङ|sindhupalchowk=सिन्धुपाल्चोक|kavre=काभ्रे|dolakha=दोलखा|ramechhap=रामेछाप|melamchi=मेलम्ची|rasuwa=रसुवा|panchkhal=पाँचखाल|nepalgunj=नेपालगन्ज|ghorahi=घोराही|gulariya=गुलरिया|pyuthan=प्युठान|rolpa=रोल्पा|tulsipur=तुलसीपुर|kohalpur=कोहलपुर|lamahi=लमही|rajapur=राजापुर|rukum-east=रुकुम पूर्व|rukum-west=रुकुम पश्चिम|pokhara=पोखरा|kawasoti=कावासोती|lekhnath=लेखनाथ|tanahu=तनहुँ|gorkha=गोरखा|syangja=स्याङ्जा|parbat=पर्वत|arughat=आरुघाट|tatopani=तातोपानी|myagdi=म्याग्दी|baglung=बागलुङ|lamjung=लमजुङ|manang=मनाङ|attaria=अत्तरिया|attariya=अत्तरिया|mahendranagar=महेन्द्रनगर|dadeldhura=डडेल्धुरा|tikapur=टीकापुर|achham=अछाम|doti=डोटी|baitadi=बैतडी|darchula=दार्चुला|belauri=बेलौरी|bhajani=भजनी|bajura=बाजुरा|bajhang=बझाङ|dhangadi=धनगढी|dhangadhi=धनगढी|surkhet=सुर्खेत|salyan=सल्यान|dailekh=दैलेख|gamgad=गमगढी|kalikot=कालीकोट|heldung=हेल्डुङ|dolpa=डोल्पा|jajarkot=जाजरकोट|jumla=जुम्ला|butwal=बुटवल|bhairahawa=भैरहवा|parasi=परासी|taulihawa=तौलिहवा|naya-mill=नयाँ मिल|krishnanagar=कृष्णनगर|gulmi=गुल्मी|amuwa=अमुवा|palpa=पाल्पा|bardaghat=बर्दघाट|arghakhanchi=अर्घाखाँची|gandaki=गण्डकी|koshi=कोशी प्रदेश|madhesh=मधेश प्रदेश|bagmati=बागमती प्रदेश|karnali=कर्णाली प्रदेश|lumbini=लुम्बिनी प्रदेश|sudurpashchim=सुदूरपश्चिम प्रदेश|khotang=खोटाङ|siddharthanagar=सिद्धार्थनगर|jhapa=झापा|morang=मोरङ|sunsari=सुनसरी|sankhuwasabha=संखुवासभा|ilam=इलाम""".split("|"))
FED_HOSPITAL = {"hos-fed-bir": "वीर अस्पताल", "hos-fed-kanti": "कान्ति बाल अस्पताल", "hos-fed-mental": "मानसिक अस्पताल", "hos-fed-teku": "शुक्रराज ट्रपिकल तथा सरुवा रोग अस्पताल",
                "hos-fed-maternity": "परोपकार प्रसूति तथा स्त्रीरोग अस्पताल", "hos-fed-nardevi": "नरदेवी आयुर्वेद केन्द्रीय चिकित्सालय", "hos-fed-civil": "निजामती अस्पताल",
                "hos-fed-birendra": "श्री वीरेन्द्र अस्पताल", "hos-fed-police": "प्रहरी अस्पताल"}
PREFIX_NE = [("aut-nea-po-", "नेपाल विद्युत प्राधिकरण प्रादेशिक कार्यालय, {}"), ("aut-nea-", "नेपाल विद्युत प्राधिकरण वितरण केन्द्र, {}"), ("aut-ntc-pd-", "नेपाल टेलिकम प्रादेशिक निर्देशनालय, {}"),
             ("aut-nhrc-", "राष्ट्रिय मानव अधिकार आयोगको कार्यालय, {}"), ("aut-nrb-", "नेपाल राष्ट्र बैंक, {}"), ("agr-vet-", "भेटेरिनरी अस्पताल तथा पशु सेवा केन्द्र, {}")]
JUNK_MAIL = re.compile(r"^(j|a|x|info|test|abc)@gmail\.com$|gmail\.ocm$|gmai\.com$|gamil\.com$|neaplpost\.gov\.np$|gmil\.com$", re.I)


def nepali_name(l, district_ne):
    n = re.sub("[\u200b-\u200d\ufeff]", "", l["name_ne"]).strip()
    n = n.replace("कार्यलाय", "कार्यालय")
    n = re.sub(r"^भू्?\.प्र\.का\.?\s*", "भूमि प्रशासन कार्यालय, ", n)
    n = re.sub(r"^भूमि प्रशासन कार्यालय (?=\S)", "भूमि प्रशासन कार्यालय, ", n)
    n = re.sub(r"^ना\.का\.\s*", "नापी कार्यालय, ", n)
    n = re.sub(r"^जि\.ट्रा\.प्र\.?\s*", "जिल्ला ट्राफिक प्रहरी ", n)
    n = re.sub(r"^दु\.स\.का\.\s*", "दूरसञ्चार कार्यालय, ", n)
    if l["key"] == "hos-bhim":
        return "भिम अस्पताल, सिद्धार्थनगर"  # the list says Taulihawa; the hospital's own site says Siddharthanagar 13, Rupandehi
    if l["key"].startswith("aut-ssf-") and "सामाजिक सुरक्षा" not in n:
        n = "सामाजिक सुरक्षा कोष, " + n
    n = re.sub(r"^वृत्त\s+", "प्रहरी वृत्त, ", n)
    n = re.sub(r"\s+", " ", n).replace(" ,", ",").strip(" ,-")
    if not re.search("[ऀ-ॿ]", n):
        if l["key"] in FED_HOSPITAL:
            return FED_HOSPITAL[l["key"]]
        for pre, form in PREFIX_NE:
            if l["key"].startswith(pre):
                return form.format(PLACE_NE[l["key"][len(pre):]])
        raise SystemExit("no Nepali name for " + l["key"])
    return n


def digits(s):
    return re.sub(r"\D", "", (s or "").translate(DEV))


def load(sub):
    out = {}
    for p in sorted(glob.glob(os.path.join(UNITS, sub, "*.jsonl"))):
        for l in open(p, encoding="utf-8"):
            if l.strip():
                r = json.loads(l)
                if sub == "read" and r["key"] in out and out[r["key"]]["opened"] and not r["opened"]:
                    continue
                out[r["key"]] = r
    return out


def role_of(post):
    roles = []
    t = post.lower()
    if re.search("सूचना अधिकृत|सुचना अधिकृत", post) or "सूचना अधिकारी" in post or "सूचना अधिकरी" in post or "सुचना अधिकारी" in post or "information officer" in t:
        roles.append("information_officer")
    if "प्रवक्ता" in post or "spokes" in t:
        roles.append("spokesperson")
    if "गुनासो" in post or "नोडल" in post or "grievance" in t or "complaint" in t:
        roles.append("grievance_officer")
    if re.search(r"कार्यालय प्रमुख|^(का\.?मु\.?|कामू|निमित्त|नि\.?)? ?प्रमुख|प्रम[ुू]ख प्रशा[^ ]*|^प्र\.प्र\.अ|प्र\.भ\.|chief|office head", post) and "उप" not in post[:3]:
        roles.append("office_head")
    if not roles and re.search("(स्र|श्र)े*(स्|ष्)तेदार|रजिष्?ट्?टा?्?रार|रजिस्ट्रार|रजिष्ट्रार|रजिष्टार|मुख्य न्यायाधिवक्ता|डिभिजन प्रमुख|डिभिजनल वन अधिकृत|Superintending Engineer|सुपरिट|सुपरिन्ट|Superinten|Superitend|निर्देशक|Director|महानिरीक्षक|प्रमुख (?:नापी|उद्योग|कोष)|आयोजना प्रमुख|कारागार प्रशासक|अस्पताल प्रमुख|Joint Secretary|वन अधिकृत", post) and not re.match("उप", post):
        roles.append("other" if re.search("तेदार|रजिष्|रजिस्", post) else "office_head")  # a court's registrar runs its office; the judge heads the court
    return roles


def person(p, extra=""):
    name, post, phone, email = [re.sub("[\u200b-\u200d\ufeff]", "", x or "").strip() for x in p]
    if not re.sub(r"[.\-\s]", "", name) and not digits(phone):
        return []
    return [{"role": r, "role_as_written": post or extra, "name": name if re.sub(r"[.\-\s]", "", name) and "V2" not in name else "", "title": "", "phone": "" if phone in ("-", "—") else phone, "email": email}
            for r in role_of(post) or ([extra] if extra else [])]


def good_number(n, area):
    """A number as people can dial it, or "" when the list's cell is broken. A landline that lost its first zero in a
    spreadsheet gets it back only when it starts with the area code its own district uses."""
    m = re.match(r"^00977-\(0\)(\d{1,2})- ?(\d{6,7})$", n)
    if m:  # 00977-(0)21-590993 is dialled 021-590993 inside Nepal
        return "0" + m.group(1) + "-" + m.group(2)
    d = digits(n)
    if d.startswith("977") and len(d) >= 11:
        return n
    if len(d) == 8 and area and ("0" + d).startswith(area) and not d.startswith("0"):
        return "0" + d[:len(area) - 1] + "-" + d[len(area) - 1:]
    ok = len(d) in (3, 4, 6) or (len(d) == 7 and area in ("", "01")) or (len(d) == 9 and d[0] == "0") or (len(d) == 10 and d[:2] in ("97", "98", "96")) or d.startswith(("1660", "1810", "1800"))
    return n if ok else ""


def split_numbers(pairs):
    out = []
    for label, number in pairs:
        parts = re.split(r"\s*[/,#|]\s*(?=\+?[\d०-९(][\d०-९() -]{5,})", number or "")
        first = digits(parts[0])
        for i, n in enumerate(parts):
            d = digits(n)
            intl = re.match(r"^(\+?(?:977|९७७)[- ][\d०-९]{1,2}[- ]) ?", parts[0])
            if i and len(d) in (6, 7) and intl:
                n = intl.group(1) + n.strip()  # "+977-1-4212954/4212953"
            elif i and len(d) in (6, 7) and re.match(r"^\+?[\d०-९]{2,3}[- ]", parts[0]):
                n = re.match(r"^(\+?[\d०-९]{2,3}[- ])", parts[0]).group(1) + n.strip()  # "021-512588/512717": the second number takes the same area code
            if d:
                n = re.sub(r"^\(\+?(?:977|९७७)\)[- ]*", "", n.strip())  # "(+977)-071-418020" is dialled 071-418020 in Nepal
                if len(digits(n)) == 6 and i == 0:  # printed without its area code beside a full number of the same office
                    full = next((x for _, x in out if len(digits(x)) == 9 and digits(x).startswith("0")), "")
                    if full:
                        area = re.match(r"^[\d०-९]{3}", full)
                        n = (area.group(0) if area else digits(full)[:3]) + "-" + n
                if not re.search(r"(\d)\1{5}$", digits(n)):  # 444444 is a filler, not a number
                    out.append((label, n))
    return out


def raw(l, r, live, area, dropped):
    """One record in the shape base() reads, from the list row and the office's own page."""
    people, phones, emails, notes = [], [], [], []
    info = "सूचना अधिकारी"
    for p in [] if live else l.get("staff") or []:
        people += person(p)
    if live:
        for p in r["staff"]:
            people += person(p)
        phones = [x for x in split_numbers(r["phones"]) if not re.fullmatch(r"9771\d{6}", digits(x[1]))]  # "+977-1-522985" lacks a digit
        emails = [e for e in r["emails"] if ".gv.np" not in e]
        if l["key"].startswith(("aut-ciaa-", "aut-nhrc-", "pol-")):
            r = dict(r, toll_free=[])  # the head office's own line, shown on every branch page
    from_list = []
    lh, li = l.get("listed_head"), l.get("listed_info")
    roles = {p["role"] for p in people}
    if lh and any(lh) and ("office_head" not in roles or l["key"] in KEEP_LISTED_HEAD):
        people = [p for p in people if p["role"] != "office_head"] + person(lh, "office_head")[:0]
        q = [re.sub("[\u200b-\u200d\ufeff]", "", x or "").strip() for x in lh]
        people.append({"role": "office_head", "role_as_written": q[1] or "कार्यालय प्रमुख", "name": q[0], "title": "", "phone": q[2], "email": q[3]})
        from_list.append("office head")
    if li and any(li) and "information_officer" not in roles:
        q = [re.sub("[\u200b-\u200d\ufeff]", "", x or "").strip() for x in li]
        if digits(q[2]) or re.sub(r"[.\-\s]", "", q[0]):
            people.append({"role": "information_officer", "role_as_written": info, "name": "" if q[0] in ("-", "") else q[0], "title": "", "phone": "" if q[2] == "-" else q[2].replace(" / -", ""), "email": q[3]})
            from_list.append("information officer")
    if not phones:
        phones = [(("" if "मो.नं" not in a else "मोबाइल"), b) for a, b in split_numbers(l.get("listed_phones") or [])]
        if phones and live:
            from_list.append("phone")
    if not emails:
        emails = [e.strip(" ,") for e in l.get("listed_emails") or []]
        if emails and live:
            from_list.append("email")
    kept = []
    for a, b in phones:
        if live:
            m = re.match(r"^(.*\d) ?\((Ext\.? ?\d+|[^()\d][^()]*|24 Hours[^()]*)\)$", b)
            if m:  # "977-041-426498 (Ext. 110)"
                a, b = a or m.group(2), m.group(1)
            b = re.sub(r"^\(0\)(\d{1,2})- ?", r"0\1-", b)
            b = re.sub(r"^00977-\(0\)(\d{1,2})- ?", r"0\1-", b)
            d = digits(b)
            g = good_number(b, area) if len(d) == 8 and d[0] != "0" and area and ("0" + d).startswith(area) else b
        else:
            g = good_number(b, area)
        if g:
            kept.append((a, g))
        else:
            dropped.append((l["key"], b))
    phones = kept
    emails = [e for e in emails if not JUNK_MAIL.search(e)]
    for p in people:
        if JUNK_MAIL.search(p["email"]):
            p["email"] = ""
    seen, ph = set(), []
    good = [x for x in phones if len(digits(x[1])) != 9 or digits(x[1]).startswith("0")]
    if live and phones and not good and l.get("listed_phones"):  # the site writes its number one digit short: the parent's list has it whole
        phones, note_short = split_numbers(l["listed_phones"]), True
        from_list.append("phone")
    for a, b in phones:
        a = "" if re.fullmatch(r"(सम्पर्क जानकारी|सम्पर्क|सम्पर्क ठेगाना|फोन|फोन नं\.?|कार्यालय|सम्पर्क नं\.?|सम्पर्क नम्बर|ल्यान्डलाइन|Office Land Line|PSTN|कार्यालयको फोन|टेलिफोन|टेलिफोन नं\.?|Phone|PHONE|Telephone|Office|Contact|Phone Number)\s*:?", a or "") else a
        k = digits(b).lstrip("0")
        if k and k not in seen:
            seen.add(k)
            ph.append({"label": a, "number": b})
    toll = []
    if live:
        for a, b in r["toll_free"]:
            d = digits(b)
            if d.startswith(("1660", "1800", "1810")) or len(d) in (3, 4):
                toll.append({"label": a, "number": b})
        toll += [p for p in ph if digits(p["number"]).startswith(("1660", "1800", "1810")) and p["number"] not in [t["number"] for t in toll]]
        ph = [p for p in ph if not digits(p["number"]).startswith(("1660", "1800", "1810"))]
        for p in ph:
            if p["label"] in ("Mobile", "कार्यालय जानकारी") and not digits(p["number"])[-10:].startswith("9"):
                p["label"] = ""  # a landline under the page's "Mobile" heading
    note = (r.get("note") or "").strip() if live and not re.search("filler|toll free", r.get("note") or "") else ""
    from_list = list(dict.fromkeys(from_list))
    if live and from_list:
        s = " and ".join([", ".join(from_list[:-1]), from_list[-1]] if len(from_list) > 1 else from_list)
        note = (note + f" The {s} on this card {'comes' if len(from_list) == 1 else 'come'} from the parent office's list.").strip()
    return {
        "key": l["key"], "opened": True, "name_ne": l["name_ne"], "name_en": "", "province": "", "website": (r.get("final_url") or r["url"]) if live else l.get("website", ""),
        "address": (r["address"] if live else "") or l.get("address", ""), "phones": ph, "fax": r["fax"] if live else "", "toll_free": toll,
        "emails": [{"email": e} for e in dict.fromkeys(emails)], "people": people,
        "complaints": [{"label": a, "url": u} for a, u in (r["complaint_links"] if live else []) if re.match(r"https?://", u or "") and "gunaso.opmcm" not in u and "carousel-detail" not in u and not re.match(r"https?://\d+\.\d+\.", u)],
        "whatsapp": r["whatsapp"] if live else "", "viber": "",
        "social": {k: r[k] for k in ("facebook", "x", "youtube", "instagram", "tiktok") if r.get(k) and "61579323450904" not in r[k]} if live else {},
        "latest_date_seen": r["newest_date"] if live else "", "read_on": ((r.get("retrieved_at") or READ_DAY)[:10] if live else (l.get("retrieved_at") or READ_DAY)[:10]),
        "pages_read": [(r.get("final_url") or r["url"])] if live else [l["source"]],
    }, note


EN_FORM = [
    ("lro-", "Land Administration Office, {}"), ("hc-", "High Court, {}"), ("dc-", "District Court, {}"), ("gao-d-", "District Government Attorney Office, {}"), ("gao-h-", "High Government Attorney Office, {}"),
    ("gao-s-", "Special Government Attorney Office, {}"), ("gao-chief-", "Office of the Chief Attorney, {} Province"), ("pol-district-", "District Police Office, {}"), ("pol-traffic-", "Traffic Police Office, {}"),
    ("pol-province-", "Province Police Office, {}"), ("pol-circle-", "Police Circle, {}"), ("post-district-", "District Post Office, {}"), ("post-directorate-", "Postal Directorate, {}"),
    ("elo-district-", "District Election Office, {}"), ("elo-province-", "Province Election Office, {}"), ("hlt-ayu-", "Ayurveda Health Centre, {}"), ("hlt-pd-", "Health Directorate, {} Province"),
    ("hlt-lmc-", "Health Supply Management Centre, {} Province"), ("hlt-tc-", "Health Training Centre, {} Province"), ("hlt-lab-", "Public Health Laboratory, {} Province"), ("hlt-hp-", "Health Promotion Centre, {} Province"),
    ("hos-ayu-", "Ayurveda Hospital, {}"), ("aut-ntc-", "Nepal Telecom Office, {}"), ("aut-psc-", "Public Service Commission Office, {}"), ("aut-ciaa-", "CIAA Office, {}"), ("aut-ssf-", "Social Security Fund Office, {}"),
    ("rdo-hed-", "Heavy Equipment Division, {}"), ("rdo-mo-", "Mechanical Office, {}"), ("rdo-frsmo-", "Federal Road Supervision and Monitoring Office, {}"), ("ind-csio-", "Cottage and Small Industry Office, {}"),
    ("ind-iso-", "Integrated Service Office, {}"), ("ind-doc-", "Commerce, Supplies and Consumer Protection Office, {}"), ("ind-iccd-", "Industry, Commerce and Consumer Protection Directorate, {}"),
    ("ind-ocr-", "Office of the Company Registrar, {}"), ("agr-akc-", "Agriculture Knowledge Centre, {}"), ("agr-quarantine-", "Plant Quarantine Office, {}"), ("agr-vet-", "Veterinary Hospital and Livestock Service Expert Centre, {}"),
    ("agr-food-division-", "Food Technology and Quality Control Division Office, {}"), ("agr-food-import-", "Food Import Export Quality Certification Office, {}"), ("agr-food-", "Food Technology and Quality Control Office, {}"),
]


def english(key, kind, district):
    if key in NAME_EN:
        return NAME_EN[key]
    for pre, form in EN_FORM:
        if key.startswith(pre):
            return form.format(" ".join(w.capitalize() for w in key[len(pre):].split("-")))
    if key.startswith("tmo-"):
        words = key.split("-")[1:]
        lic = "license" in words
        return "Transport Management Office, " + " ".join(w.capitalize() for w in words if w != "license") + (" (driving licence)" if lic else "")
    place = " ".join(w.capitalize() for w in key.split("-", 1)[1].split("-"))
    return f"{kind}, {place}"


def add_units(offices, changes, base, province_of, district_ne, area_of):
    lists, reads = load("lists"), load("read")
    with open(os.path.join(UNITS, "districts-found.json"), encoding="utf-8") as f:
        found = {r["key"]: r["district"] for r in json.load(f)}  # read on official pages, source beside each
    have = {o["id"] for o in offices}
    added = 0
    logos = []
    dropped = []
    names = {}
    for l in lists.values():
        names[l["name_ne"].strip()] = names.get(l["name_ne"].strip(), 0) + 1
    order = {g[0]: i for i, g in enumerate(G)}
    for key, l in sorted(lists.items(), key=lambda kv: order[GROUP_OF.get(kv[1]["kind"], kv[1]["kind"])]):
        if key in LEAVE_OUT:
            continue
        if key.startswith("hos-fed-"):  # the ministry's page is undated and repeats one hospital's details for another: names and sites only
            l = dict(l, listed_phones=[], listed_emails=[], listed_head=None, listed_info=None, address="")
        if "giwms-admin" in (l.get("website") or "") or "web.archive.org" in (l.get("website") or ""):
            l = dict(l, website="")
        assert key not in have, key
        r = reads.get(key) or {}
        when = (r.get("retrieved_at") or READ_DAY)[:10]
        live = bool(r.get("opened")) and when >= OLDEST and when[:4].isdigit() and bool(r.get("phones") or r.get("emails") or r.get("staff"))
        kind = l["kind"]
        group = GROUP_OF.get(kind, kind)
        dn = district_ne.get(l.get("district", ""), "")
        rec, note = raw(l, r, live, area_of.get(l.get("district", ""), ""), dropped)
        rec["name_ne"] = nepali_name(l, dn)
        if l["name_ne"] and names[l["name_ne"].strip()] > 1:
            rec["name_ne"] += ", " + (dn or {"Bagmati": "बागमती प्रदेश"}.get(l.get("province", ""), ""))
            rec["name_ne"] = rec["name_ne"].strip(" ,")
        o = base(rec, "district", group, english(key, kind, l.get("district", "")))
        o["name_en_source"] = "translation"
        if l.get("name_en") and re.search("[A-Za-z]", l["name_en"]):
            o["name_en"], o["name_en_source"] = {"aut-nea": "Nepal Electricity Authority, ", "aut-ntc": "Nepal Telecom, ", "aut-nhrc": "National Human Rights Commission, "}.get("-".join(key.split("-")[:2]), "") + l["name_en"].strip(), "site"
        site_en = (r.get("name_en") or "").strip() if live else ""
        if site_en and key not in DROP_NAME_EN and re.search(r"office", site_en, re.I) and len(site_en) < 90 and key not in NAME_EN:
            o["name_en"], o["name_en_source"] = site_en, "site"
        o["district"] = l.get("district", "") or DISTRICT.get(key, "") or found.get(key, "")
        o["province"] = province_of.get(o["district"], "") or l.get("province", "")
        o["status"] = "live" if live else "listed"
        o["found_via"] = "listed on " + l["source"]
        o["note"] = (o["note"] + " " + note).strip()
        o["keywords"] = " ".join(x for x in (SEARCH.get(group, ""), l.get("parent", ""), (r.get("name_ne") or "") if live else "") if x)
        offices.append(o)
        added += 1
        if r.get("opened") and r.get("logo"):
            logos.append({"id": key, "logo": r["logo"], "page": r.get("final_url") or r["url"]})
    if dropped:
        with open(os.path.join(UNITS, "numbers-left-out.json"), "w", encoding="utf-8") as f:
            json.dump([{"id": k, "written": n} for k, n in dropped], f, ensure_ascii=False, indent=1)
    return added, logos


def group_names():
    return {k: [k, v] for k, v in KIND_NE.items() if k not in GROUP_OF}


def group_notes():
    return KIND_NOTE
