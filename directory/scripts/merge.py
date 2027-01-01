#!/usr/bin/env python3
"""Merge the research files into one source-of-truth data file for the directory.

Reads  data/research/{federal,commissions,authorities,provinces,cities,districts}.json,
       data/research/dao/batch-*.jsonl (each district office's own staff page) and
       data/research/prov/ministries.jsonl (provincial ministries' own home pages),
       data/research/chrome/*.jsonl (offices read in a browser inside Nepal, with each page's link list) and
       data/research/local/bagmati.txt (Bagmati Province's own list of its local levels)
Writes data/directory.json, data/offices.csv, data/people.csv, data/phones.csv

Rules kept here on purpose:
- Every contact value is copied as the office's own site wrote it. Nothing is added from memory.
- status: "live"   = the office's own site opened and was read on READ_ON
          "listed" = the address, and sometimes a phone and email, come from an official page that opened (named in found_via); the office's own site was not opened
          "unconfirmed" = the address comes from a web search only; the site did not open from our reader, so no contact is shown
- English names: taken from the site when it shows one (name_en_source "site"); otherwise from an official list ("list", local levels) or an unofficial translation ("translation").
"""
import csv, glob, json, os, re, sys

import reads as own_site  # noqa: E402  (same folder)
import units  # noqa: E402  (same folder)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(ROOT, "data", "research")
OUT = os.path.join(ROOT, "data")
READ_ON = "2026-12-28"

DEV = str.maketrans("०१२३४५६७८९", "0123456789")


def load(name):
    with open(os.path.join(R, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


# ---------- classification of the federal, commission and authority slices ----------
# key -> (category, group label, English name used when the site shows none)
FED = {
    "president": ("federal", "Head of state", "Office of the President"),
    "vice-president": ("federal", "Head of state", "Office of the Vice President"),
    "opmcm": ("federal", "Prime Minister's Office", "Office of the Prime Minister and Council of Ministers"),
    "hello-sarkar": ("federal", "Prime Minister's Office", "Hello Sarkar (government grievance line)"),
    "mof": ("federal", "Ministry", "Ministry of Finance"),
    "moha": ("federal", "Ministry", "Ministry of Home Affairs"),
    "mofa": ("federal", "Ministry", "Ministry of Foreign Affairs"),
    "mod": ("federal", "Ministry", "Ministry of Defence"),
    "moljpa": ("federal", "Ministry", "Ministry of Law, Justice and Parliamentary Affairs"),
    "mohfs": ("federal", "Ministry", "Ministry of Health and Food Hygiene"),
    "moes": ("federal", "Ministry", "Ministry of Education and Sports"),
    "mosti": ("federal", "Ministry", "Ministry of Science, Technology and Innovation"),
    "moic": ("federal", "Ministry", "Ministry of Information and Communication"),
    "moafe": ("federal", "Ministry", "Ministry of Agriculture, Forests and Environment"),
    "moid": ("federal", "Ministry", "Ministry of Infrastructure Development"),
    "moewri": ("federal", "Ministry", "Ministry of Energy, Water Resources and Irrigation"),
    "moics": ("federal", "Ministry", "Ministry of Industry, Commerce and Supplies"),
    "molcfaga": ("federal", "Ministry", "Ministry of Land Management, Cooperatives, Federal Affairs and General Administration"),
    "tourism": ("federal", "Ministry", "Ministry of Culture, Tourism and Civil Aviation"),
    "moyle": ("federal", "Ministry", "Ministry of Youth, Labour and Employment"),
    "mowcgss": ("federal", "Ministry", "Ministry of Women, Children, Gender and Sexual Minorities and Social Security"),
    "house-of-representatives": ("federal", "Federal Parliament", "House of Representatives"),
    "national-assembly": ("federal", "Federal Parliament", "National Assembly"),
    "supreme-court": ("federal", "Judiciary and law", "Supreme Court"),
    # commissions slice
    "attorney-general": ("federal", "Judiciary and law", "Office of the Attorney General"),
    "psc": ("commission", "Constitutional body", "Public Service Commission (Lok Sewa Aayog)"),
    "ecn": ("commission", "Constitutional body", "Election Commission"),
    "ciaa": ("commission", "Constitutional body", "Commission for the Investigation of Abuse of Authority"),
    "oag": ("commission", "Constitutional body", "Office of the Auditor General"),
    "nhrc": ("commission", "Constitutional body", "National Human Rights Commission"),
    "nnrfc": ("commission", "Constitutional body", "National Natural Resources and Fiscal Commission"),
    "nwc": ("commission", "Constitutional body", "National Women Commission"),
    "ndc": ("commission", "Constitutional body", "National Dalit Commission"),
    "ninc": ("commission", "Constitutional body", "National Inclusion Commission"),
    "inc": ("commission", "Constitutional body", "Indigenous Nationalities Commission"),
    "madhesi": ("commission", "Constitutional body", "Madhesi Commission"),
    "tharu": ("commission", "Constitutional body", "Tharu Commission"),
    "muslim": ("commission", "Constitutional body", "Muslim Commission"),
    "npc": ("commission", "Other commission", "National Planning Commission"),
    "nic": ("commission", "Other commission", "National Information Commission"),
    "ugc": ("commission", "Other commission", "University Grants Commission"),
    "erc": ("commission", "Other commission", "Electricity Regulatory Commission"),
    "nvc": ("commission", "Other commission", "National Vigilance Centre"),
    # authorities slice
    "nrb": ("authority", "Regulator", "Nepal Rastra Bank"),
    "sebon": ("authority", "Regulator", "Securities Board of Nepal"),
    "nia": ("authority", "Regulator", "Nepal Insurance Authority"),
    "nta": ("authority", "Regulator", "Nepal Telecommunications Authority"),
    "caan": ("authority", "Regulator", "Civil Aviation Authority of Nepal"),
    "ndrrma": ("authority", "Authority and board", "National Disaster Risk Reduction and Management Authority"),
    "ibn": ("authority", "Authority and board", "Investment Board Nepal"),
    "ntb": ("authority", "Authority and board", "Nepal Tourism Board"),
    "nea": ("authority", "Public utility and company", "Nepal Electricity Authority"),
    "ntc": ("authority", "Public utility and company", "Nepal Telecom"),
    "kukl": ("authority", "Public utility and company", "Kathmandu Upatyaka Khanepani Limited"),
    "nepse": ("authority", "Public utility and company", "Nepal Stock Exchange"),
    "ssf": ("authority", "Fund", "Social Security Fund"),
    "epf": ("authority", "Fund", "Employees Provident Fund"),
    "cit": ("authority", "Fund", "Citizen Investment Trust"),
    "police": ("authority", "Department and service", "Nepal Police"),
    "ird": ("authority", "Department and service", "Inland Revenue Department"),
    "customs": ("authority", "Department and service", "Department of Customs"),
    "passports": ("authority", "Department and service", "Department of Passports"),
    "immigration": ("authority", "Department and service", "Department of Immigration"),
    "dotm": ("authority", "Department and service", "Department of Transport Management"),
    "donidcr": ("authority", "Department and service", "Department of National ID and Civil Registration"),
    "ocr": ("authority", "Department and service", "Office of the Company Registrar"),
}

PROVINCES = ["Koshi", "Madhesh", "Bagmati", "Gandaki", "Lumbini", "Karnali", "Sudurpashchim"]
PROVINCE_NE = {"Koshi": "कोशी", "Madhesh": "मधेश", "Bagmati": "बागमती", "Gandaki": "गण्डकी",
               "Lumbini": "लुम्बिनी", "Karnali": "कर्णाली", "Sudurpashchim": "सुदूरपश्चिम"}
PKIND = {
    "chief-minister-office": ("Chief Minister's Office", "Office of the Chief Minister and Council of Ministers", "मुख्यमन्त्री तथा मन्त्रिपरिषद्को कार्यालय"),
    "province-assembly": ("Provincial Assembly", "Provincial Assembly", "प्रदेश सभा"),
    "province-psc": ("Provincial Public Service Commission", "Provincial Public Service Commission", "प्रदेश लोक सेवा आयोग"),
    "province-head-office": ("Province Head's Office", "Office of the Province Head", "प्रदेश प्रमुखको कार्यालय"),
    "province-ministry": ("Provincial ministry", "", ""),
}
# unofficial English names of provincial ministries, keyed by (province, first label of the linked host)
PMIN_EN = {
    ("Koshi", "moeap"): "Ministry of Economic Affairs and Planning",
    ("Koshi", "mopid"): "Ministry of Physical Infrastructure Development",
    ("Koshi", "moial"): "Ministry of Internal Affairs and Law",
    ("Koshi", "moh"): "Ministry of Health",
    ("Koshi", "mowsie"): "Ministry of Drinking Water, Irrigation and Energy",
    ("Koshi", "mosd"): "Ministry of Social Development",
    ("Koshi", "moiac"): "Ministry of Industry, Agriculture and Cooperatives",
    ("Koshi", "motfe"): "Ministry of Tourism, Forests and Environment",
    ("Bagmati", "mofe"): "Ministry of Agriculture, Livestock, Forests and Environment Development",
    ("Bagmati", "moial"): "Ministry of Internal Affairs, Law and Cooperatives",
    ("Bagmati", "moh"): "Ministry of Health and Social Development",
    ("Bagmati", "mopid"): "Ministry of Physical Infrastructure Development",
    ("Bagmati", "moeap"): "Ministry of Economic Affairs and Planning",
    ("Bagmati", "mowsei"): "Ministry of Drinking Water, Energy and Irrigation",
    ("Bagmati", "moicla"): "Ministry of Industry, Tourism, Labour and Transport",
    ("Gandaki", "mof"): "Ministry of Economic Affairs",
    ("Gandaki", "mopid"): "Ministry of Physical Infrastructure Development and Transport Management",
    ("Gandaki", "molmac"): "Ministry of Agriculture, Land Management and Cooperatives",
    ("Gandaki", "mofesc"): "Ministry of Forests and Environment",
    ("Gandaki", "moh"): "Ministry of Health",
    ("Gandaki", "mosdys"): "Ministry of Social Development, Youth and Sports",
    ("Gandaki", "motics"): "Ministry of Industry and Tourism",
    ("Gandaki", "moewrws"): "Ministry of Energy, Water Resources and Drinking Water",
    ("Lumbini", "moeap"): "Ministry of Economic Affairs and Planning",
    ("Lumbini", "moial"): "Ministry of Internal Affairs, Law, Industry and Transport",
    ("Lumbini", "molmac"): "Ministry of Agriculture, Land Management and Cooperatives",
    ("Lumbini", "morud"): "Ministry of Urban Development, Energy, Irrigation and Drinking Water",
    ("Lumbini", "mopid"): "Ministry of Physical Infrastructure Development",
    ("Lumbini", "moitfe"): "Ministry of Forests and Environment",
    ("Lumbini", "mosd"): "Ministry of Social Development",
    ("Lumbini", "mohp"): "Ministry of Health",
}

# district (as the Home Ministry page writes it after the comma) -> (English, province).
# The province of a district is fixed by the Constitution's schedule; it is not taken from the page.
DISTRICTS = {
    "ताप्लेजुङ": ("Taplejung", "Koshi"), "पाँचथर": ("Panchthar", "Koshi"), "इलाम": ("Ilam", "Koshi"), "झापा": ("Jhapa", "Koshi"),
    "मोरङ": ("Morang", "Koshi"), "सुनसरी": ("Sunsari", "Koshi"), "धनकुटा": ("Dhankuta", "Koshi"), "तेह्रथुम": ("Terhathum", "Koshi"),
    "संखुवासभा": ("Sankhuwasabha", "Koshi"), "भोजपुर": ("Bhojpur", "Koshi"), "सोलुखुम्बु": ("Solukhumbu", "Koshi"),
    "ओखलढुंगा": ("Okhaldhunga", "Koshi"), "खोटाङ": ("Khotang", "Koshi"), "उदयपुर": ("Udayapur", "Koshi"),
    "सप्तरी": ("Saptari", "Madhesh"), "सिराहा": ("Siraha", "Madhesh"), "धनुषा": ("Dhanusha", "Madhesh"), "महोत्तरी": ("Mahottari", "Madhesh"),
    "सर्लाही": ("Sarlahi", "Madhesh"), "रौतहट": ("Rautahat", "Madhesh"), "बारा": ("Bara", "Madhesh"), "पर्सा": ("Parsa", "Madhesh"),
    "सिन्धुली": ("Sindhuli", "Bagmati"), "रामेछाप": ("Ramechhap", "Bagmati"), "दोलखा": ("Dolakha", "Bagmati"),
    "सिन्धुपाल्चोक": ("Sindhupalchok", "Bagmati"), "काभ्रेपलाञ्चोक": ("Kavrepalanchok", "Bagmati"), "ललितपुर": ("Lalitpur", "Bagmati"),
    "भक्तपुर": ("Bhaktapur", "Bagmati"), "काठमाडौं": ("Kathmandu", "Bagmati"), "नुवाकोट": ("Nuwakot", "Bagmati"), "रसुवा": ("Rasuwa", "Bagmati"),
    "धादिङ": ("Dhading", "Bagmati"), "मकवानपुर": ("Makwanpur", "Bagmati"), "चितवन": ("Chitwan", "Bagmati"),
    "गोरखा": ("Gorkha", "Gandaki"), "लमजुङ": ("Lamjung", "Gandaki"), "तनहुँ": ("Tanahun", "Gandaki"), "स्याङ्जा": ("Syangja", "Gandaki"),
    "कास्की": ("Kaski", "Gandaki"), "मनाङ": ("Manang", "Gandaki"), "मुस्ताङ": ("Mustang", "Gandaki"), "म्याग्दी": ("Myagdi", "Gandaki"),
    "पर्वत": ("Parbat", "Gandaki"), "बागलुङ": ("Baglung", "Gandaki"), "नवलपुर": ("Nawalpur", "Gandaki"),
    "गुल्मी": ("Gulmi", "Lumbini"), "पाल्पा": ("Palpa", "Lumbini"), "परासी": ("Parasi", "Lumbini"), "रुपन्देही": ("Rupandehi", "Lumbini"),
    "कपिलवस्तु": ("Kapilvastu", "Lumbini"), "अर्घाखाँची": ("Arghakhanchi", "Lumbini"), "प्यूठान": ("Pyuthan", "Lumbini"),
    "रोल्पा": ("Rolpa", "Lumbini"), "रुकुम पूर्व": ("Rukum East", "Lumbini"), "दाङ": ("Dang", "Lumbini"), "बाँके": ("Banke", "Lumbini"),
    "बर्दिया": ("Bardiya", "Lumbini"),
    "रुकुम पश्चिम": ("Rukum West", "Karnali"), "सल्यान": ("Salyan", "Karnali"), "सुर्खेत": ("Surkhet", "Karnali"), "दैलेख": ("Dailekh", "Karnali"),
    "जाजरकोट": ("Jajarkot", "Karnali"), "डोल्पा": ("Dolpa", "Karnali"), "जुम्ला": ("Jumla", "Karnali"), "कालिकोट": ("Kalikot", "Karnali"),
    "मुगु": ("Mugu", "Karnali"), "हुम्ला": ("Humla", "Karnali"),
    "बाजुरा": ("Bajura", "Sudurpashchim"), "बझाङ": ("Bajhang", "Sudurpashchim"), "अछाम": ("Achham", "Sudurpashchim"), "डोटी": ("Doti", "Sudurpashchim"),
    "कैलाली": ("Kailali", "Sudurpashchim"), "कञ्चनपुर": ("Kanchanpur", "Sudurpashchim"), "डडेलधुरा": ("Dadeldhura", "Sudurpashchim"),
    "बैतडी": ("Baitadi", "Sudurpashchim"), "दार्चुला": ("Darchula", "Sudurpashchim"),
}
# web-address slug -> district key above, used when the page spells a district differently
SLUG_DISTRICT = {re.sub(r"[^a-z]", "", v[0].lower()): v for v in DISTRICTS.values()}
SLUG_DISTRICT.update({
    "nawalparasieast": ("Nawalparasi (Bardaghat Susta East)", "Gandaki"),
    "nawalparasiwest": ("Nawalparasi (Bardaghat Susta West)", "Lumbini"),
    # the Home Ministry's own addresses spell these five differently
    "terathum": ("Terhathum", "Koshi"), "mahotari": ("Mahottari", "Madhesh"),
    "sindhulpalchok": ("Sindhupalchok", "Bagmati"), "makawanpur": ("Makwanpur", "Bagmati"), "tanahu": ("Tanahun", "Gandaki"),
})

CITY_PROVINCE = {
    "kathmandu": "Bagmati", "lalitpur": "Bagmati", "bharatpur": "Bagmati", "hetauda": "Bagmati",
    "pokhara": "Gandaki", "biratnagar": "Koshi", "dharan": "Koshi", "itahari": "Koshi",
    "birgunj": "Madhesh", "janakpurdham": "Madhesh", "kalaiya": "Madhesh", "jeetpursimara": "Madhesh",
    "butwal": "Lumbini", "ghorahi": "Lumbini", "tulsipur": "Lumbini", "nepalgunj": "Lumbini", "dhangadhi": "Sudurpashchim",
}
CITY_EN = {"lalitpur": "Lalitpur", "bharatpur": "Bharatpur", "janakpurdham": "Janakpurdham"}

# extra words people search by (not shown on the page)
KEYWORDS = {
    "psc": "lok sewa loksewa aayog psc exam vacancy", "ecn": "nirvachan aayog election voter", "ciaa": "akhtiyar ciaa corruption",
    "oag": "auditor mahalekha", "nhrc": "manav adhikar human rights", "nrb": "nrb central bank rastra", "sebon": "sebon dhitopatra securities share ipo",
    "nia": "beema bima insurance", "nta": "telecom doorsanchar", "caan": "caan aviation airport", "nea": "nea bijuli electricity",
    "ndrrma": "bipad disaster neoc", "police": "prahari police", "ird": "tax pan vat kar rajaswa", "customs": "bhansar",
    "passports": "rahadani passport", "immigration": "adhyagaman visa", "dotm": "yatayat licence license bluebook",
    "donidcr": "rastriya parichayapatra national id nid birth registration", "ocr": "company registrar", "ntc": "ntc namaste telecom",
    "kukl": "khanepani water", "ssf": "ssf samajik suraksha", "epf": "sanchaya kosh", "cit": "nagarik lagani kosh", "nepse": "nepse stock share",
    "hello-sarkar": "hello sarkar gunaso complaint grievance", "opmcm": "opmcm pm prime minister singha durbar", "mof": "mof artha finance budget",
    "moha": "moha griha home", "mofa": "mofa pararastra foreign", "president": "rastrapati sheetal niwas", "vice-president": "uparastrapati",
    "supreme-court": "sarbochha adalat court", "attorney-general": "mahanyayadhibakta", "npc": "yojana aayog planning",
    "nic": "suchana aayog rti right to information", "house-of-representatives": "pratinidhi sabha parliament sansad",
    "national-assembly": "rastriya sabha parliament sansad", "kathmandu": "kmc ktm mahanagar", "ntb": "tourism paryatan",
}

# elected heads are left out: the directory is for focal persons (support, complaints, spokesperson, information)
DROP_ROLE = re.compile(r"^(का\.? ?वा\.? ?)?(नगर ?)?(उप[-– ]? ?)?(नगर ?)?(प्रमुख)$")

# short public notes on entries where the source itself is unclear. Written by the editor, facts from the page read.
NOTES = {
    "ecn": "The site links two different X accounts (footer and contact page); the footer one is shown. The site shows no phone for the spokesperson.",
    "attorney-general": "A third number in the site's top bar (+977-1-4200000) looks like a template placeholder and is left out.",
    "ndrrma": "The third telephone number is copied as the site writes it and seems to have one digit too many.",
    "nhrc": "The site gives two different fax numbers; the footer one is shown.",
    "ssf": "The WhatsApp and Viber number is given by the site for contributors working abroad. The site's pages differ on whether 1116 works from Ncell.",
    "national-assembly": "One secretariat serves both houses. The site's footer table gives a different information officer line (01-4200124) from its officer block; the officer block, which matches the House of Representatives site, is shown.",
    "house-of-representatives": "One secretariat serves both houses, so the contacts are shared with the National Assembly.",
    "nepse": "Read from the contact page. The home page's information officer box was empty when read.",
    "koshi-ocmcm": "Read from the province portal (koshi.gov.np). The office's own site did not open, so no officers are named.",
    "police": "The site lists spokesperson numbers by office, without names. District police numbers are on the site and not copied here.",
    "nta": "Only the first part of a very long home page was read, so officers named lower down may be missing.",
    "ntc": "Only the first part of a very long page was read. Regional office contacts are on the site and not copied here.",
    "psc": "The site shows no complaint channel on the pages read.",
    "madhesi": "The site spells its name Madheshi. A second address for the commission did not open, so which one is current could not be compared.",
    "hello-sarkar": "1111 is the government's grievance hotline as shown on the portal.",
    "kathmandu": "1180 and 16600105511 are the city's call centre numbers as shown on the site.",
    "bagmati-assembly": "The site gives desk numbers for the information officer and assistant spokesperson without names.",
    "birgunj": "The office phone shown by the site is the information officer's own number.",
}


def whole(t):
    """The dial target of one whole number: a short code, a toll-free line, a mobile, a landline with its area code, or a
    foreign number with its country code. Anything else, like +977 and a landline without its area code, gives "": it would
    ring somewhere else."""
    d = re.sub(r"[\s\-+.]", "", t)
    if not d.isdigit():
        return ""
    if d.startswith("00977"):
        t, d = "+" + d[2:], d[2:]
    if t.strip().startswith("+") or (d.startswith("977") and len(d) >= 10):
        # many sites write +977-01-...; the dial link drops that extra 0, the text on the page stays as written
        d = re.sub(r"^9770", "977", d)
        if d.startswith("977"):
            return "+" + d if re.fullmatch(r"977([1-9]\d{7}|9[678]\d{8})", d) else ""
        return "+" + d if 9 <= len(d) <= 13 else ""
    # 1618 before an area code and number is the telecom's recorded notice line of that number
    if re.fullmatch(r"\d{3,5}|0[1-9]\d{7}|9[678]\d{8}|1(66|80|81)0\d{7}|16180[1-9]\d{7}", d):
        return d
    return ""


def tel_href(s):
    """A tel: target only when the written number can be dialled as it stands. Of a run of lines, like 01-4117192-199, the first."""
    t = (s or "").translate(DEV)
    if re.search(r"[A-Za-z/,;(]", t):
        return ""
    run = re.fullmatch(r"(.*\d)\s*-\s*\d{1,3}\s*", t)
    return whole(t) if not run else ((whole(run.group(1)) if len(re.sub(r"\D", "", run.group(1))) >= 9 else "") or whole(t))


def clean(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


INVISIBLE = re.compile("[\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")


def num(s):
    """A number as written, minus characters nobody can see (some sites carry them inside a number)."""
    return clean(INVISIBLE.sub("", s or "")).replace("\u2014", "-").replace("\u2013", "-")  # long dashes inside a number become a hyphen


def norm_url(u):
    u = clean(u)
    if not u:
        return ""
    if u.startswith("//"):
        u = "https:" + u
    if not re.match(r"^[a-z]+:", u):
        u = "https://" + u
    return u


def people_of(o):
    seen, out = {}, []
    for p in o.get("people", []):
        role = p.get("role", "other")
        raw = clean(p.get("role_as_written"))
        if role == "other" and DROP_ROLE.match(raw):
            continue
        name = clean(p.get("name"))
        key = (name, clean(p.get("phone")), clean(p.get("email")))
        if key in seen:  # one person holding two roles: keep one row, add the role tag
            if role not in seen[key]["roles"] and role != "other":
                seen[key]["roles"].append(role)
            continue
        rec = {"roles": [role], "role_as_written": raw, "name": name, "title": clean(p.get("title")),
               "phone": clean(p.get("phone")), "tel": tel_href(p.get("phone")), "email": clean(p.get("email"))}
        seen[key] = rec
        out.append(rec)
    order = {"office_head": -1, "spokesperson": 0, "assistant_spokesperson": 1, "information_officer": 2, "grievance_officer": 3, "other": 4}
    out.sort(key=lambda r: min(order.get(x, 9) for x in r["roles"]))
    return out


def base(o, cat, group, name_en_fallback):
    live = bool(o.get("opened"))
    name_ne = clean(o.get("name_ne"))
    name_en = clean(o.get("name_en"))
    src = "site" if name_en else "translation"
    if not name_en:
        name_en = name_en_fallback
    if not name_ne:
        # the site did not open: fall back to the name the office was searched by (Nepali part before any bracket)
        name_ne = clean(re.sub(r"\(.*?\)", "", o.get("asked_name", "")))
    rec = {
        "id": o["key"], "cat": cat, "group": group,
        "name_ne": name_ne, "name_en": name_en, "name_en_source": src,
        "province": o.get("province", ""), "district": "",
        "website": norm_url(o.get("website")),
        "status": "live" if live else "unconfirmed",
        "found_via": clean(o.get("website_found_via")),
        "address": "", "phones": [], "fax": "", "toll_free": [], "emails": [], "people": [],
        "complaints": [], "whatsapp": "", "viber": "", "social": {},
        "latest_date_seen": "", "sources": [], "read_on": o.get("read_on") or READ_ON, "note": NOTES.get(o["key"], ""),
        "keywords": KEYWORDS.get(o["key"], ""),
    }
    has_listed_contact = bool(o.get("phones") or o.get("emails"))
    if live or has_listed_contact:
        rec["address"] = clean(o.get("address"))
        rec["phones"] = [{"label": clean(p.get("label")), "number": num(p.get("number")), "tel": tel_href(num(p.get("number")))}
                         for p in o.get("phones", []) if num(p.get("number"))]
        rec["emails"] = [{"label": clean(e.get("label")), "email": clean(e.get("email"))}
                         for e in o.get("emails", []) if MAIL_OK.match(clean(e.get("email"))) and not BAD_EMAIL.search(clean(e.get("email")))
                         and not ("सदस्य" in clean(e.get("label")) and PERSONAL_MAIL.search(clean(e.get("email"))))]
    if live:
        rec["fax"] = clean(o.get("fax"))
        for p in o.get("toll_free", []):
            n = num(p.get("number"))
            if not n:
                continue
            line = {"label": clean(p.get("label")), "number": n, "tel": tel_href(n)}
            digits = re.sub(r"\D", "", n.translate(DEV))
            if digits.startswith("1") and (len(digits) <= 5 or len(digits) >= 10):
                rec["toll_free"].append(line)
            else:  # the site marks an ordinary landline or mobile as toll-free or hotline: shown as a plain line with the site's own label
                line["label"] = line["label"] or "टोल फ्री"
                rec["phones"].append(line)
        people = []
        for p in o.get("people", []):
            q = dict(p)
            q["phone"] = num(q.get("phone"))
            em = clean(q.get("email"))
            if em and (BAD_EMAIL.search(em) or not MAIL_OK.match(em)):
                q["email"] = ""
                rec["note"] = (rec["note"] + " One officer's email is left out because the site writes it with a spelling slip.").strip()
            people.append(q)
        rec["people"] = people_of({"people": people})
        for c in o.get("complaints", []):
            c2 = {"label": clean(c.get("label")), "url": norm_url(c.get("url")) if c.get("url") else "",
                  "phone": clean(c.get("phone")), "email": clean(c.get("email"))}
            if "giwms-admin" in c2["url"]:
                continue  # the site system's own back door, not an address for the public
            if c2["url"] or c2["phone"] or c2["email"]:
                rec["complaints"].append(c2)
        rec["whatsapp"] = clean(o.get("whatsapp"))
        rec["viber"] = clean(o.get("viber"))
        rec["social"] = {k: norm_url(v) for k, v in (o.get("social") or {}).items() if clean(v)}
        rec["latest_date_seen"] = clean(o.get("latest_date_seen"))
        rec["sources"] = [norm_url(u) for u in o.get("pages_read", []) if clean(u)]
    return rec


def load_lines(pattern):
    rows = []
    for path in sorted(glob.glob(os.path.join(R, pattern))):
        with open(path, encoding="utf-8") as f:
            rows += [json.loads(line) for line in f if line.strip()]
    return rows


def host_of(u):
    h = re.sub(r"^https?://", "", clean(u).lower()).split("/")[0]
    return h[4:] if h.startswith("www.") else h


GOV_URL = re.compile(r"^https?://[a-z0-9.-]+\.gov\.np(/\S*)?$")
# kinds of local level, as the district offices' link lists write them
LOCAL_KIND = [
    (re.compile(r"उप\s*-?\s*महानगरपालिका"), "Sub-metropolitan city"),
    (re.compile(r"महानगरपालिका"), "Metropolitan city"),
    (re.compile(r"नगर\s*पालिका|न\.?\s?पा\.?$"), "Municipality"),
    (re.compile(r"गाउँ+पालिका|गाँउपालिका|गाउँ\s+पालिका|गाउपालिका"), "Rural municipality"),
]
ROLE_MAP = {"chief_district_officer": "office_head", "complaints_officer": "grievance_officer"}
# a mail address the site itself writes with a spelling slip is left out, with a note, so nobody writes to a wrong domain
PERSONAL_MAIL = re.compile(r"@(gmail|yahoo|hotmail|outlook)\.")  # a member's personal address is left out; office and officer addresses stay
BAD_EMAIL = re.compile(r"@gmial\.com$|@gamil\.com$|\.gov\.no$|@gmile\.|@gmil\.|@\d+gmail\.|@gmail\.(?!com$)|@\.")
MAIL_OK = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


MISSION = re.compile(r"nepalembassy|nepalmission|nepalconsulate")


def second_day(r):
    """Tidy one record read on 29 Dec 2026 before it is used."""
    r["people"] = [dict(p, role="other" if p.get("role") == "chief_administrative_officer" else p.get("role")) for p in r.get("people") or []]
    r["phones"] = [dict(p, label="" if clean(p.get("label")) in ("सम्पर्क ठेगाना", "Contact information", "फोन", "फोन नं.", "Phone", "Phone Numbers", "Phone Number", "Telephone", "PHONE", "फोन नं", "सम्पर्क", "सम्पर्क फोन:") else p.get("label")) for p in r.get("phones") or []]
    have = {digits_of(p.get("number")).lstrip("0") for p in r["phones"]}
    toll = []
    for t in r.get("toll_free") or []:
        d = digits_of(t.get("number")).lstrip("0")
        hot = re.search(r"hot", clean(t.get("label")), re.I)
        if any(d and (d in h or h in d) for h in have if len(h) > 5):
            continue  # the site's template repeats the ordinary office line as "toll free"
        if MISSION.search(r["website"]) or (6 <= len(d) <= 9):
            r["phones"].append({"label": "Hotline" if hot else "", "number": t.get("number")})  # an ordinary line abroad or a landline without its zero
        else:
            toll.append(t)
    r["toll_free"] = toll
    if r["key"] == "lg-bajhang-5":
        r["phones"] = []  # the footer number is an elected vice chair's own mobile
    if r["key"] == "lg-kapilvastu-10":  # the Nepali page of the same site names no complaints officer
        r["people"] = [dict(p, name="हिमलाल बिश्वकर्मा") for p in r["people"] if p["role"] != "grievance_officer"]
    return r


def dao_record(rec, r):
    """Fill a district office record from its own staff page (read live)."""
    rec["status"] = "live"
    rec["address"] = clean(r.get("address"))
    notes = []
    for p in r.get("phones", []):
        if clean(p.get("number")):
            rec["phones"].append({"label": clean(p.get("label")).strip(":- "), "number": clean(p["number"]), "tel": tel_href(p["number"])})
    for p in r.get("toll_free", []):
        num = clean(p.get("number"))
        if not num:
            continue
        label = clean(p.get("label")).strip("() ")
        if num.translate(DEV).startswith("1"):
            rec["toll_free"].append({"label": label, "number": num, "tel": tel_href(num)})
        else:  # the site marks an ordinary landline or mobile as toll-free: show it as a plain line with the site's own label
            rec["phones"].append({"label": label or "टोल - फ्री", "number": num, "tel": tel_href(num)})
    for e in r.get("emails", []):
        em = clean(e.get("email"))
        if em and not BAD_EMAIL.search(em):
            rec["emails"].append({"label": clean(e.get("label")).strip(":- "), "email": em})
    people = []
    for p in r.get("people", []):
        q = dict(p)
        q["role"] = ROLE_MAP.get(p.get("role"), p.get("role", "other"))
        em = clean(q.get("email"))
        if em and (BAD_EMAIL.search(em) or not MAIL_OK.match(em)):
            q["email"] = ""
            notes.append("One officer's email is left out because the site writes it with a spelling slip.")
        people.append(q)
    rec["people"] = people_of({"people": people})
    soc = {k: norm_url(v) for k, v in (r.get("social") or {}).items() if k != "other" and clean(v)}
    if "moha_nepal" in soc.get("x", "").lower():
        soc.pop("x")  # the link goes to the ministry's account, not the office's own
    rec["social"] = soc
    rec["latest_date_seen"] = clean(r.get("last_updated_as_written"))
    rec["sources"] = [norm_url(r.get("final_url"))]
    if not rec["phones"] and not rec["toll_free"]:
        notes.append("The site's contact block shows no office phone.")
    if not any("office_head" in p["roles"] for p in rec["people"]):
        notes.append("The staff page shows no Chief District Officer row.")
    rec["note"] = " ".join(dict.fromkeys(notes))
    return rec


# English names from page titles that are out of date, misspelt or only an acronym: the editor's translation is used instead
DROP_EN = {"moid", "moyle", "molcfaga", "nea", "dotm", "ocr", "moics"}
NEW_PMIN_EN = {
    ("Madhesh", "mof"): "Ministry of Finance", ("Madhesh", "mohcl"): "Ministry of Home, Communication and Law",
    ("Madhesh", "mofe"): "Ministry of Forests and Environment", ("Madhesh", "mopid"): "Ministry of Physical Infrastructure Development",
    ("Madhesh", "molmac"): "Ministry of Land Management, Agriculture and Cooperatives", ("Madhesh", "mohp"): "Ministry of Health and Population",
    ("Madhesh", "mowsed"): "Ministry of Energy, Irrigation and Drinking Water", ("Madhesh", "moec"): "Ministry of Education and Culture",
    ("Madhesh", "mocsast"): "Ministry of Industry, Commerce and Tourism", ("Madhesh", "molt"): "Ministry of Labour and Transport",
    ("Madhesh", "mossw"): "Ministry of Sports and Social Welfare",
    ("Sudurpashchim", "moial"): "Ministry of Internal Affairs and Law", ("Sudurpashchim", "mosd"): "Ministry of Social Development",
    ("Sudurpashchim", "molmac"): "Ministry of Land Management, Agriculture and Cooperatives",
    ("Karnali", "moeap"): "Ministry of Economic Affairs and Planning", ("Karnali", "mosd"): "Ministry of Social Development",
    ("Karnali", "mopiud"): "Ministry of Physical Infrastructure and Urban Development",
    ("Karnali", "mowred"): "Ministry of Water Resources and Energy Development",
    ("Karnali", "molmac"): "Ministry of Land Management, Agriculture and Cooperatives",
    ("Karnali", "moitfe"): "Ministry of Industry, Tourism, Forest and Environment",
    ("Karnali", "moial"): "Ministry of Internal Affairs and Law",
}
# addresses that an official page links and that answer with "not found" or a certificate warning, replaced by the working address of the same site
ADDRESS_FIX = {"dri.gov.np": "https://dri.gov.np/", "nepalconsular.gov.np": "https://nepalconsular.gov.np/", "neb.gov.np": "https://neb.gov.np/"}
# local levels whose own site is at another address than the one the district's list links (each opened on 31 December 2026; it shows the office's name and district)
LOCAL_SITE = {"lg-shahidbhumimun": "https://sahidbhumimun.gov.np/", "lg-tilagufamun": "https://tilaguphamun.gov.np/",
              "lg-nalgaadmun": "https://tribeninalgaadmun.gov.np/", "lg-diprungchuichummamun": "https://diprungmun.gov.np/"}
FOOTER_HEAD = re.compile(r"महत्त्वपूर्ण लि")  # a site's footer block of general links: not a statement that the body is under the ministry
# unofficial English names of offices that ministries link, keyed by host
LINKED_EN = {
    "nepaltrust.gov.np": "Office of Nepal Trust", "ppmo.gov.np": "Public Procurement Monitoring Office",
    "fcgo.gov.np": "Financial Comptroller General Office", "pfmtc.gov.np": "Public Finance Management Training Centre",
    "pdmo.gov.np": "Public Debt Management Office", "pension.gov.np": "Pension Management Office",
    "lawcommission.gov.np": "Nepal Law Commission", "dri.gov.np": "Department of Revenue Investigation",
    "dmli.gov.np": "Department of Money Laundering Investigation", "ifa.gov.np": "Institute of Foreign Affairs",
    "nepalconsular.gov.np": "Consular Service Department", "nscsec.gov.np": "Secretariat of the National Security Council",
    "dohs.gov.np": "Department of Health Services", "mec.gov.np": "Medical Education Commission",
    "dftqc.gov.np": "Department of Food Technology and Quality Control", "klib.gov.np": "Kaiser Library",
    "cehrd.gov.np": "Department of Education", "nast.gov.np": "Nepal Academy of Science and Technology",
    "moecdc.gov.np": "Curriculum Development Centre", "neb.gov.np": "National Examinations Board",
    "censorboard.gov.np": "Central Film Censor Board", "narc.gov.np": "Nepal Agricultural Research Council",
    "doanepal.gov.np": "Department of Agriculture", "dls.gov.np": "Department of Livestock Services",
    "aitc.gov.np": "Agriculture Information and Training Centre", "sqcc.gov.np": "Seed Quality Control Centre",
    "npponepal.gov.np": "Plant Quarantine and Pesticide Management Centre", "nddb.gov.np": "National Dairy Development Board",
    "dor.gov.np": "Department of Roads", "nso.gov.np": "Nepal Ship Office",
    "dwssm.gov.np": "Department of Water Supply and Sewerage Management", "doli.gov.np": "Department of Local Infrastructure",
    "bgjcl.com": "Budhigandaki Hydropower Company Limited", "wecs.gov.np": "Water and Energy Commission Secretariat",
    "dwri.gov.np": "Department of Water Resources and Irrigation", "doed.gov.np": "Department of Electricity Development",
    "aepc.gov.np": "Alternative Energy Promotion Centre", "vucl.org": "Electricity Generation Company Limited",
    "rpgcl.com": "National Transmission Grid Company Limited", "hidcl.org.np": "Hydroelectricity Investment and Development Company Limited",
    "dos.gov.np": "Survey Department", "dolma.gov.np": "Department of Land Management and Archive",
    "deoc.gov.np": "Department of Cooperatives", "lmtc.gov.np": "Land Management Training Centre",
    "ctrc.gov.np": "Cooperative Training and Research Centre", "lirc.gov.np": "Land Problem Resolution Committee",
    "ncra.gov.np": "National Cooperative Regulatory Authority", "coopmc.gov.np": "Office of the Problematic Cooperatives Management Committee",
    "doa.gov.np": "Department of Archaeology", "nepalcopyright.gov.np": "Nepal Copyright Registrar's Office",
    "languagecommission.gov.np": "Language Commission", "namuda.gov.np": "Nepal Academy of Music and Drama",
    "nepalacademy.gov.np": "Nepal Academy", "nafanepal.org": "Nepal Academy of Fine Arts",
    "sanskritiksansthan.gov.np": "Cultural Corporation", "pashupati.gov.np": "Pashupati Area Development Trust",
    "lumbinidevtrust.gov.np": "Lumbini Development Trust", "tourismdepartment.gov.np": "Department of Tourism",
    "nepalairlines.com.np": "Nepal Airlines Corporation", "dofe.gov.np": "Department of Foreign Employment",
    "feb.gov.np": "Foreign Employment Board Secretariat", "feo.gov.np": "Foreign Employment Office",
    "oshc.gov.np": "Occupational Safety and Health Centre", "cjcc.gov.np": "Central Child Justice Committee",
    "cll.org.np": "Central Law Library", "jcs.gov.np": "Judicial Council", "mediationcouncil.gov.np": "Mediation Council",
    "dmpc.moha.gov.np": "Department of Management of Proceeds of Crime", "dopm.gov.np": "Department of Prison Management",
    "nepalbarcouncil.org.np": "Nepal Bar Council", "njanepal.org.np": "National Judicial Academy",
    "nepalhajj.moha.gov.np": "Secretariat of the Nepal Hajj Committee", "donc.moha.gov.np": "Department of Narcotics Control",
    "aljc.moha.gov.np": "Inquiry Commission on Unfair Transactions (Meter Interest), 2079",
    "doaa.gov.np": "Department of Ayurveda and Alternative Medicine", "dda.gov.np": "Department of Drug Administration",
    "heoc.gov.np": "Health Emergency and Disaster Management Unit", "postalservice.gov.np": "Department of Postal Services",
    "doinepal.gov.np": "Department of Information and Broadcasting", "dop.gov.np": "Department of Printing",
    "presscouncilnepal.gov.np": "Press Council Nepal", "rss.com.np": "Rastriya Samachar Samiti (National News Agency)",
    "gorkhapatra.org.np": "Gorkhapatra Corporation", "psbnepal.gov.np": "Public Service Broadcasting Nepal",
    "ntv.org.np": "Nepal Television", "radionepal.gov.np": "Radio Broadcasting Service Development Committee (Radio Nepal)",
    "film.gov.np": "Film Development Board", "spc.gov.np": "Security Printing Development Committee", "adboard.gov.np": "Advertisement Board",
    "dudbc.gov.np": "Department of Urban Development and Building Construction", "utkhpl.org.np": "Upper Tamakoshi Hydropower Limited",
    "doind.gov.np": "Department of Industry", "doc.gov.np": "Department of Commerce, Supplies and Consumer Protection",
    "nbsm.gov.np": "Nepal Bureau of Standards and Metrology", "dmgnepal.gov.np": "Department of Mines and Geology",
    "mcsipc.gov.np": "Micro, Cottage and Small Industries Promotion Centre", "hetaudacement.org.np": "Hetauda Cement Industry Limited",
    "tepc.gov.np": "Trade and Export Promotion Centre", "ucil.org.np": "Udayapur Cement Industry Limited", "nal.com.np": "Nepal Aushadhi Limited",
    "dicl.org.np": "Dhaubadi Iron Company Limited", "idm.org.np": "Industrial District Management Limited",
    "iedi.org.np": "Industrial Enterprise Development Institute", "nepaltransit.gov.np": "Nepal Transit and Warehousing Company Limited",
    "fmtc.org.np": "Food Management and Trading Company Limited", "noc.org.np": "Nepal Oil Corporation",
    "stcnepal.com": "Salt Trading Corporation Limited", "nitdb.gov.np": "Nepal Intermodal Transport Development Board",
    "seznepal.gov.np": "Special Economic Zone Authority, Nepal", "narchives.gov.np": "National Archives",
    "hanumandhokamuseum.gov.np": "Hanuman Dhoka Palace Museum", "nationalmuseum.gov.np": "National Museum", "patanmuseum.gov.np": "Patan Museum",
    "tiairport.com.np": "Tribhuvan International Airport", "monastery.gov.np": "Buddhist Philosophy Promotion and Monastery Development Committee",
    "taragaon.gov.np": "Taragaon Development Committee", "dol.gov.np": "Department of Labour and Occupational Safety",
    "vsdta.gov.np": "National Vocational Training Academy", "epsnepal.gov.np": "Employment Permit System (EPS) Section",
    "leojhapa.gov.np": "Labour and Employment Office, Bhadrapur, Jhapa", "janakpur.leo.gov.np": "Labour and Employment Office, Janakpurdham, Dhanusha",
    "loba.gov.np": "Labour and Employment Office, Teku, Kathmandu", "leopokhara.gov.np": "Labour and Employment Office, Pokhara, Kaski",
    "leobutwal.gov.np": "Labour and Employment Office, Butwal, Rupandehi", "leonepalgunj.gov.np": "Labour and Employment Office, Nepalgunj, Banke",
    "leosurkhet.gov.np": "Labour and Employment Office, Birendranagar, Surkhet", "leodhangadhi.gov.np": "Labour and Employment Office, Dhangadhi, Kailali",
    "vsdtaitahari.gov.np": "Vocational Training Centre, Itahari, Sunsari", "swc.org.np": "Social Welfare Council",
    "ncrc.gov.np": "National Child Rights Council", "juddhabarunbkt.moha.gov.np": "Juddha Fire Brigade Office, Bhaktapur",
    "apf.gov.np": "Armed Police Force, Nepal",
}
SAME_BODY = {"bipad.gov.np"}  # the disaster authority's portal: the authority is already listed under its own site
OFFICE_WORD = re.compile(r"विभाग|कार्यालय|केन्द्र|प्राधिकरण|बोर्ड|समिति|परिषद|कोष|प्रतिष्ठान|आयोग|निर्देशनालय|संस्थान|निगम|कम्पनी|पुस्तकालय|सचिवालय|"
                         r"Department|Office|Authority|Board|Council|Centre|Center|Fund|Commission|Institute|Corporation|Company|Academy", re.I)
NOT_OFFICE = re.compile(r"प्रणाली|ड्यासबोर्ड|डयासबोर्ड|Dashboard|System|इमेल|गेटपास|login", re.I)
# district names as Bagmati Province's list writes them, where they differ from the Home Ministry's spelling
DISTRICT_ALIAS = {"काठमाण्डौं": "काठमाडौं", "काठमाण्डौ": "काठमाडौं", "काठमाडाैं": "काठमाडौं", "मोरङ्ग": "मोरङ", "मोरंग": "मोरङ", "दाङ्ग": "दाङ",
                  "सोलुखुम्वु": "सोलुखुम्बु", "ओखलढुङ्गा": "ओखलढुंगा", "काभ्रेपलान्चोक": "काभ्रेपलाञ्चोक", "कन्चनपुर": "कञ्चनपुर",
                  "मुस्ताङ्": "मुस्ताङ", "डडेल्धुरा": "डडेलधुरा", "प्युठान": "प्यूठान", "रुपन्देही": "रुपन्देही", "रूपन्देही": "रुपन्देही",
                  "नवलपरासी बर्दघाट सुस्ता पश्चिम": "परासी", "रुकुम(पश्चिम भाग)": "रुकुम पश्चिम", "रुकुम (पश्चिम भाग)": "रुकुम पश्चिम",
                  "बझाङ्ग": "बझाङ", "सिरहा": "सिराहा"}
BAGMATI_SRC = "https://ocmcm.bagamati.gov.np/pages/local-level-details/"


def linked_record(oid, cat, group, name_ne, name_en, src, url, province="", district=""):
    return {"id": oid, "cat": cat, "group": group, "name_ne": name_ne, "name_en": name_en, "name_en_source": "translation",
            "province": province, "district": district, "website": norm_url(url), "status": "listed", "found_via": "linked from " + src,
            "address": "", "phones": [], "fax": "", "toll_free": [], "emails": [], "people": [], "complaints": [],
            "whatsapp": "", "viber": "", "social": {}, "latest_date_seen": "", "sources": [src],
            "read_on": READ_ON, "note": "", "keywords": ""}


def build():
    offices = []
    chrome = {}
    for r in load_lines("chrome/*.jsonl"):
        if r.get("key") and r.get("opened"):
            r = second_day(dict(r)) if r.get("read_on") else dict(r)
            final = norm_url(r.get("final_url") or "")
            if final and host_of(final) == host_of(r.get("website") or ""):
                r["website"] = final  # same site, the address the page settles on (for example without www)
            chrome[r["key"]] = r
    ministries = {m["key"]: m for m in load_lines("prov/ministries.jsonl") if m.get("opened")}
    ministries.update(chrome)
    # ----- federal, commissions, authorities
    for slice_name in ("federal", "commissions", "authorities"):
        for o in load(slice_name)["offices"]:
            cat, group, en = FED[o["key"]]
            c = chrome.get(o["key"])
            if c:  # read later in a browser inside Nepal: that read replaces the "did not open" record
                o = {**o, **{k: v for k, v in c.items() if k != "key" and (k != "website_found_via" or v)}}
                if o["key"] in DROP_EN:
                    o["name_en"] = ""
                o["name_en"] = re.sub(r"\s+Nepal$", "", clean(o.get("name_en"))) if o["key"] == "mohfs" else o.get("name_en", "")
            rec = base(o, cat, group, en)
            if o["key"] == "attorney-general":
                rec["phones"] = [p for p in rec["phones"] if p["label"] != "top bar"]
            if o["key"] == "kukl":
                rec["name_en_source"] = "site"
            if o["key"] == "hello-sarkar":
                rec["name_en"] = "Hello Sarkar Gunaso"  # the first words of the portal's own page title
                rec["name_ne"] = "हेलो सरकार"
            offices.append(rec)
    # ----- provinces
    for o in load("provinces")["offices"]:
        prov, kind = o["province"], o["kind"]
        group, en_kind, ne_kind = PKIND[kind]
        if kind == "province-ministry":
            host = re.sub(r"^https?://", "", o["website"]).split(".")[0]
            en = PMIN_EN[(prov, host)] + ", " + prov + " Province"
            m = ministries.get(o["key"])
            if m:  # the ministry's own home page opened: its contacts replace the ones from the province portal
                o = {**o, **{k: v for k, v in m.items() if k not in ("key", "website")}}
                rec = base(o, "province", group, en)
                if rec["name_en_source"] == "site" and prov.lower()[:5] not in rec["name_en"].lower():
                    rec["name_en"] = rec["name_en"] + " (" + prov + " Province)"
                rec["emails"] = [e for e in rec["emails"] if MAIL_OK.match(e["email"])]
                for p in rec["people"]:
                    if p["phone"].lower() == "none":
                        p["phone"], p["tel"] = "", ""
            else:
                rec = base(o, "province", group, en)
                rec["status"] = "listed"
                rec["sources"] = [norm_url(u) for u in o.get("pages_read", []) if clean(u)]
        else:
            en = en_kind + ", " + prov + " Province"
            c = chrome.get(o["key"])
            if c:
                o = {**o, **{k: v for k, v in c.items() if k not in ("key", "province", "kind") and (k != "website_found_via" or v)}}
            rec = base(o, "province", group, en)
            # a site name such as "Province Public Service Commission" does not say which province: add it
            if rec["name_en_source"] == "site" and prov.lower()[:5] not in rec["name_en"].lower():
                rec["name_en"] = rec["name_en"] + " (" + prov + " Province)"
            if not clean(o.get("name_ne")):
                rec["name_ne"] = ne_kind + ", " + PROVINCE_NE[prov] + " प्रदेश"
            elif PROVINCE_NE[prov] not in rec["name_ne"]:
                rec["name_ne"] = rec["name_ne"] + " (" + PROVINCE_NE[prov] + " प्रदेश)"
        rec["province"] = prov
        offices.append(rec)
    # ----- ministries of Madhesh and Sudurpashchim, as each Chief Minister's office links them
    have = {o["id"] for o in offices}
    for r in load_lines("chrome/newprov.jsonl") + load_lines("chrome/karnali.jsonl"):
        if r.get("kind") != "province-ministry" or r["key"] in have:
            continue
        if r["key"] in chrome:  # a later read that opened replaces an earlier one that did not
            r = {**r, **{k: v for k, v in chrome[r["key"]].items() if k not in ("asked_name", "website_found_via") or v}}
        prov = r["province"]
        label = host_of(r["website"]).split(".")[0]
        en = NEW_PMIN_EN[(prov, label)] + ", " + prov + " Province"
        o = dict(r)
        o["name_en"] = ""
        asked = clean(r.get("asked_name")).split(",")[0].strip()
        if not clean(o.get("name_ne")):
            o["name_ne"] = asked
        rec = base(o, "province", "Provincial ministry", en)
        if PROVINCE_NE[prov] not in rec["name_ne"]:
            rec["name_ne"] = rec["name_ne"] + " (" + PROVINCE_NE[prov] + " प्रदेश)"
        rec["province"] = prov
        if not r.get("opened") and clean(r.get("website_found_via")).startswith("linked from"):
            rec["status"] = "listed"
            rec["sources"] = [norm_url(clean(r.get("website_found_via")).replace("linked from ", ""))]
        have.add(rec["id"])
        offices.append(rec)
    # ----- districts (Home Ministry list)
    d = load("districts")
    missing = []
    dao = {host_of(r["asked_url"]).split(".")[0]: r for r in load_lines("dao/batch-*.jsonl")}
    cities = load("cities")["offices"]
    seen_hosts = {host_of(o["website"]) for o in offices} | {host_of(o.get("website")) for o in cities}
    linked, locals_ = [], []
    for i, o in enumerate(d["offices"]):
        name = clean(o["name_as_written"])
        if o["kind"] != "district-administration-office":
            continue
        slug = re.sub(r"^https?://", "", o["website"]).split(".")[0]
        en, prov = SLUG_DISTRICT.get(re.sub(r"^dao", "", slug), ("", ""))
        if not en:
            missing.append((name, o["website"]))
        rec = {
            "id": slug or "dao-%d" % i, "cat": "district", "group": "District Administration Office",
            "name_ne": name, "name_en": ("District Administration Office, " + en) if en else "",
            "name_en_source": "translation",
            "province": prov, "district": en, "website": norm_url(o["website"]), "status": "listed",
            "found_via": "linked from " + d["source_url"],
            "address": "", "phones": [], "fax": "", "toll_free": [], "emails": [], "people": [], "complaints": [],
            "whatsapp": "", "viber": "", "social": {}, "latest_date_seen": "", "sources": [d["source_url"]],
            "read_on": READ_ON, "note": "", "keywords": "",
        }
        r = dao.get(slug)
        if r and r.get("opened"):
            dao_record(rec, r)
        offices.append(rec)
        if not r:
            continue
        # other offices this district office links on its own site: coordination committee, area offices, local levels
        src = norm_url(r.get("final_url"))
        for link in r.get("local_links", []):
            nm, url = clean(link.get("name_as_written")), clean(link.get("url")).lower()
            if not GOV_URL.match(url) or "moha.gov.np" == host_of(url):
                continue
            h = host_of(url)
            if h in seen_hosts:
                continue
            kind = next((g for rx, g in LOCAL_KIND if rx.search(nm)), "")
            if kind:
                cat, group, en_name = "local", kind, kind + " in " + en + " district"
                locals_.append(None)
            elif re.search(r"जिल्ला समन्वय समिति|जि\.स\.स", nm):
                cat, group, en_name = "district", "District Coordination Committee", "District Coordination Committee, " + en
            elif re.search(r"[ईइ]लाका प्रशासन कार्यालय", nm):
                cat, group, en_name = "district", "Area Administration Office", "Area Administration Office in " + en + " district"
            else:
                continue
            seen_hosts.add(h)
            linked.append({
                "id": ("lg-" if cat == "local" else "d-") + re.sub(r"[^a-z0-9]+", "-", h.replace(".gov.np", "")).strip("-"),
                "cat": cat, "group": group, "name_ne": nm, "name_en": en_name, "name_en_source": "translation",
                "province": prov, "district": en, "website": norm_url(url), "status": "listed",
                "found_via": "linked from " + src,
                "address": "", "phones": [], "fax": "", "toll_free": [], "emails": [], "people": [], "complaints": [],
                "whatsapp": "", "viber": "", "social": {}, "latest_date_seen": "", "sources": [src],
                "read_on": READ_ON, "note": "", "keywords": "",
            })
            if cat == "district":
                offices.append(linked.pop())
    # ----- cities
    for o in cities:
        k = o["key"]
        kind = clean(o.get("kind"))
        group = "Metropolitan city" if kind.startswith("महानगर") else ("Sub-metropolitan city" if kind.startswith("उप") else "City (type not confirmed)")
        en = CITY_EN.get(k, k.title()) + " (city government)"
        rec = base(o, "local", group, en)
        rec["province"] = CITY_PROVINCE[k]
        rec["district"] = clean(o.get("district"))
        if not clean(o.get("name_ne")):
            rec["name_ne"] = clean(o.get("asked_name")) or CITY_EN.get(k, k.title())
        offices.append(rec)
    # ----- local levels as the district offices link them (their own sites are not read yet)
    offices.extend(linked)
    # ----- local levels from official lists: Bagmati Province's own list, then each district coordination committee's list
    by_host = {host_of(o["website"]): o for o in offices if o["website"]}
    by_id = {o["id"]: o for o in offices}
    special = {"ललितपुर महानगरपालिका": "lalitpur", "भरतपुर महानगरपालिका": "bharatpur"}

    def list_phones(written):
        out = []
        for part in re.split(r"\s*,\s*", num(written)):
            digits = re.sub(r"\D", "", part.translate(DEV))
            if not digits.strip("0") or set(digits) == {"9"}:  # "-", "0", "00" and 9999999999 are placeholders, not numbers
                continue
            out.append({"label": "", "number": part, "tel": tel_href(part)})
        return out

    def add_local(nm, dist_ne, dist_en, prov, url, email, phone, src):
        nm, url, email = clean(nm), clean(url), clean(email)
        if not url:  # an official page names the local level but gives no website
            key = (dist_en, re.sub(r"[\s,\-]", "", nm))
            if any((o["district"], re.sub(r"[\s,\-]", "", o["name_ne"].split(",")[0])) == key for o in offices if o["cat"] == "local"):
                return
            kind = next((g for rx, g in LOCAL_KIND if rx.search(nm)), "Municipality")
            n = 1 + sum(1 for o in offices if o["id"].startswith("lg-" + dist_en.lower().replace(" ", "") + "-"))
            o = linked_record("lg-%s-%d" % (dist_en.lower().replace(" ", ""), n), "local", kind, nm + ", " + dist_ne,
                              kind + " in " + dist_en + " district", src, "", prov, dist_en)
            o["found_via"] = "named on " + src
            offices.append(o)
            return
        phones = list_phones(phone)
        emails = [{"label": "", "email": email}] if MAIL_OK.match(email) and not BAD_EMAIL.search(email) else []
        kind = next((g for rx, g in LOCAL_KIND if rx.search(nm)), "Municipality")
        o = by_id.get(special.get(nm, "")) or by_host.get(host_of(url))
        if o is None:
            o = linked_record("lg-" + re.sub(r"[^a-z0-9]+", "-", host_of(url).replace(".gov.np", "")).strip("-"), "local", kind,
                              nm + ", " + dist_ne, kind + " in " + dist_en + " district", src, url, prov, dist_en)
            offices.append(o)
            by_host[host_of(url)] = o
        if o["cat"] == "local":
            o["district"], o["province"] = dist_en, prov
        if o["status"] == "live":
            return  # already read on its own site
        if o["status"] == "unconfirmed":  # a city whose own site did not open: the official list gives its address and contact
            o["website"], o["status"], o["name_ne"], o["group"] = norm_url(url), "listed", nm, kind
        o["found_via"], o["sources"] = "listed on " + src, [src]
        o["phones"], o["emails"], o["district"] = phones, emails, o["district"] or dist_en
        o["province"] = o["province"] or prov

    with open(os.path.join(R, "local", "bagmati.txt"), encoding="utf-8") as f:
        rows = [[c.strip() for c in line.split(" | ")] for line in f if line.strip() and not line.startswith("#")]
    for nm, dist, url, email, phone in rows:
        add_local(nm, dist, DISTRICTS[DISTRICT_ALIAS.get(dist, dist)][0], "Bagmati", url, email, phone, BAGMATI_SRC)
    dcc_by_district = {o["district"]: o for o in offices if o["group"] == "District Coordination Committee"}
    for r in load_lines("local/dcc/batch-*.jsonl"):
        site = norm_url(r.get("dcc_site") or "") if r.get("dcc_site") else ""
        if not r.get("opened"):
            continue
        # the committee's own site: update the address a district office linked, or add the committee
        c = dcc_by_district.get(r["district_en"])
        if not site:
            pass  # rows from another official list (a province portal or the district office's own page)
        elif c is None:
            c = linked_record("d-" + host_of(site).split(".")[0], "district", "District Coordination Committee",
                              "जिल्ला समन्वय समितिको कार्यालय, " + r["district_ne"], "District Coordination Committee, " + r["district_en"],
                              site, site, r["province"], r["district_en"])
            c["found_via"] = "web search; the site opened on the read date"
            offices.append(c)
        elif host_of(c["website"]) != host_of(site):
            c["website"] = site
            c["note"] = "The address the district office links did not open; this is the committee's current site."
        for x in r.get("rows", []):
            add_local(x["name"], r["district_ne"], r["district_en"], r["province"], x["website"], x["email"], x["phone"], norm_url(r["page_url"]))
    # where a full official list of a district's local levels was read, an address that only the district office links and the
    # list does not have is the same local level under another address: the list's address is kept
    full = {o["district"] for o in offices if o["cat"] == "local" and o["found_via"].startswith("listed on")}
    offices[:] = [o for o in offices if not (o["cat"] == "local" and o["found_via"].startswith("linked from") and o["district"] in full)]
    # ----- departments and other offices: (1) the bodies each ministry lists as its own on its site, (2) the Home Ministry's
    #       office list, (3) other offices that a ministry's home page links
    seen = {host_of(o["website"]) for o in offices if o["website"]}
    en_of = {o["id"]: o["name_en"] for o in offices}

    def enrich(rec, c):
        """Contacts read on the office's own home page replace the bare listing."""
        b = base({**c, "key": rec["id"]}, rec["cat"], rec["group"], rec["name_en"])
        for k in ("address", "phones", "fax", "toll_free", "emails", "people", "complaints", "whatsapp", "viber", "social", "latest_date_seen"):
            rec[k] = b[k]
        rec["note"] = (rec["note"] + " " + b["note"]).strip()
        rec["status"], rec["sources"], rec["read_on"] = "live", b["sources"] or [b["website"]], b["read_on"]
        if rec["group"].startswith("Nepal's missions"):
            # the ministry's list names the country; many sites only say "Embassy" or name the city: keep the list's name, find the site's in search
            rec["name_en"], rec["name_en_source"] = rec["name_en"] or rec["name_ne"], "site"
            rec["keywords"] = (rec.get("keywords", "") + " " + clean(c.get("name_en")) + " " + clean(c.get("name_ne"))).strip()
            if re.search(r"[,،]", clean(c.get("name_ne"))):
                rec["name_ne"] = b["name_ne"]
        else:
            short, long = clean(c.get("name_ne")), rec["name_ne"]
            if short and not (long.startswith(short) and len(long) > len(short) + 3 and c.get("read_on")):  # a branch whose site leaves out its town keeps the list's fuller name
                rec["name_ne"] = b["name_ne"]
            if clean(c.get("name_en")):
                rec["name_en"], rec["name_en_source"] = b["name_en"], "site"
        final = norm_url(c.get("final_url") or "")
        if final and host_of(final) != host_of(rec["website"]):
            rec["note"] = (rec["note"] + " The linked address now leads to " + host_of(final) + ".").strip()
        if final:
            rec["website"] = final

    # ----- local levels read later on their own site: that read replaces the bare listing. A phone that only the official list
    #       gives is kept, and the list stays among the sources
    local_by_id = {o["id"]: o for o in offices if o["cat"] == "local"}
    for r in load_lines("local/live/*.jsonl"):
        rec = local_by_id.get(r["id"])
        if rec is None or not r.get("opened"):
            continue
        listed_phones, listed_sources = rec["phones"], rec["sources"]
        rec["website"] = norm_url(r["website"])  # the address that opened; the listed one can be older
        enrich(rec, r)
        rec["note"] = (rec["note"] + " " + clean(r.get("note"))).strip()
        def digits(p):  # the lists sometimes drop the first 0 of the area code
            return re.sub(r"\D", "", p["number"].translate(DEV)).lstrip("0")

        have = {digits(p) for p in rec["phones"]}
        kept = [p for p in listed_phones if digits(p) not in have]
        if kept:
            rec["phones"] = rec["phones"] + kept
            rec["sources"] = rec["sources"] + [u for u in listed_sources if u not in rec["sources"]]
            rec["note"] = (rec["note"] + " " + ", ".join(p["number"] for p in kept) + " comes from the official list, not the office's own site.").strip()

    def add_office(group, name, url, src):
        name, url = clean(name), norm_url(clean(url))
        h = host_of(url)
        if not h or "." not in h or re.match(r"^\d+\.\d+", h) or h in seen or h in SAME_BODY:
            return None
        seen.add(h)
        url = ADDRESS_FIX.get(h, url)
        plain = bool(re.match(r"^[\x00-\x7f]+$", name))
        rec = linked_record("o-" + re.sub(r"[^a-z0-9]+", "-", re.sub(r"\.(gov|org|com|net)(\.np)?$", "", h)).strip("-"), "office", group,
                            name, LINKED_EN.get(h, name if plain else ""), src, url)
        if plain and h not in LINKED_EN:
            rec["name_en_source"] = "site"
        if rec["id"] in chrome:
            enrich(rec, chrome[rec["id"]])
        offices.append(rec)
        return rec

    def district_in(name):
        for k, v in list(DISTRICT_ALIAS.items()) + [(k, k) for k in DISTRICTS]:
            if k in name:
                return DISTRICTS[v]
        return ("", "")

    for r in load_lines("chrome/subord-*.jsonl"):
        key = r["ministry_key"]
        if key == "moha" or key not in en_of:
            continue  # the Home Ministry's list is read whole from moha/offices.txt below
        for x in r.get("offices", []):
            kind = clean(x.get("kind_as_written"))
            if not clean(x.get("website")) or FOOTER_HEAD.search(kind):
                continue
            group = "Nepal's missions abroad, under the " + en_of[key] if kind == "Diplomatic Missions" else "Under the " + en_of[key]
            add_office(group, re.sub(r"^श्री\s+|\s*।\s*$", "", clean(x["name_as_written"])), x["website"], norm_url(x.get("page") or r["ministry_site"]))
    moha_src = "https://www.moha.gov.np/offices"
    with open(os.path.join(R, "moha", "offices.txt"), encoding="utf-8") as f:
        moha_rows = [[c.strip() for c in line.split(" | ")] for line in f if line.strip() and not line.startswith("#")]
    for head, nm, url in moha_rows:
        h = host_of(url)
        if head in ("इलाका प्रशासन कार्यालय", "सीमा प्रशासन कार्यालय"):
            if h in seen:
                continue
            seen.add(h)
            group = "Area Administration Office" if head.startswith("इलाका") else "Border Administration Office"
            dn = district_in(nm)
            offices.append(linked_record("d-" + h.split(".")[0], "district", group, nm,
                                         group + (" in " + dn[0] + " district" if dn[0] else ""), moha_src, url, dn[1], dn[0]))
        else:
            add_office("Under the " + en_of["moha"], nm, url, moha_src)
    for r in load_lines("chrome/federal.jsonl"):
        if not r.get("opened") or r["key"] not in en_of:
            continue
        src = norm_url(r.get("final_url") or r["website"])
        for line in r.get("links_raw", []):
            if " => " not in line:
                continue
            text, url = line.rsplit(" => ", 1)
            text, url = clean(text), clean(url)
            if not url.startswith("http") or not OFFICE_WORD.search(text) or NOT_OFFICE.search(text) or NOT_OFFICE.search(url) or host_of(url) == host_of(src):
                continue
            add_office("Linked by the " + en_of[r["key"]], text, url, src)
    # districts written in Nepali on a city's own record become the English name used everywhere else
    for o in offices:
        if o["cat"] == "local" and o["district"] and not re.match(r"^[A-Za-z ()]+$", o["district"]):
            o["district"] = district_in(o["district"])[0] or o["district"]
    return offices, missing


# ---------------------------------------------------------------------------------------------------------------------
# Second read, added contacts and the one card format (28 Dec 2026, afternoon)
FAX_LINE = re.compile(r"^(.*\S)\s+(\+?[०-९0-9][०-९0-9-]{7,})$")
AAO_FAX = {"d-aaokatari": "०३५-४५०४४५", "d-aaosankhu": "०१४४५०९०५", "d-aaobutwal": "०७१-५४५००७",
           "d-aaotulsipur": "०८२-५२३५४१", "d-iscburtiwang": "०६८-४१००९९"}
# the Home Ministry's list shows these three offices twice, once at an address that does not open: the working one is kept
AAO_DUPLICATE = {"d-iscsirdibs": "d-iscsirdibas-moha", "d-offices-moha": "d-iscgotikhel", "d-daobaglung-moha": "d-iscburtiwang"}
BAD_SOCIAL = re.compile(r"hellomoha|moha_nepal|proactivewebdevelopers|profile\.phd|facebook\.com/?$", re.I)
ROLE_NE = {"office_head": "कार्यालय प्रमुख", "spokesperson": "प्रवक्ता", "information_officer": "सूचना अधिकारी", "grievance_officer": "गुनासो सुन्ने अधिकारी"}


def digits_of(s):
    return re.sub(r"\D", "", clean(s).translate(DEV))


def finalize(offices):
    """Apply the second read, add the committee and area office contacts, fix merged and moved offices,
    and give every office the same card. Returns (offices, changes, check)."""
    by = {o["id"]: o for o in offices}
    changes, check = [], {}
    # one name per district everywhere: the two Nawalparasi districts carry the Home Ministry's names, with the everyday names kept for search
    same = {"Nawalpur": "Nawalparasi (Bardaghat Susta East)", "Parasi": "Nawalparasi (Bardaghat Susta West)"}
    for o in offices:
        if o["district"] in same:
            o["keywords"] = (o.get("keywords", "") + " " + o["district"] + (" नवलपुर" if o["district"] == "Nawalpur" else " परासी")).strip()
            o["district"] = same[o["district"]]
        elif o["district"].startswith("Nawalparasi (Bardaghat Susta East"):
            o["keywords"] = (o.get("keywords", "") + " Nawalpur नवलपुर").strip()
        elif o["district"].startswith("Nawalparasi (Bardaghat Susta West"):
            o["keywords"] = (o.get("keywords", "") + " Parasi परासी").strip()

    # 1. district administration offices: second read of all 77 staff pages
    dao_by = {o["district"]: o for o in offices if o["group"] == "District Administration Office"}
    second = {}
    for r in load_lines("verify/dao-*.jsonl"):   # a later file holds the later read of the same district
        second[r["district_en"]] = r
    c = check["district_offices"] = {"pages": len(second), "opened": 0, "all_items_match": 0, "changed": [], "not_opened": []}
    for dn, r in second.items():
        o = dao_by.get(dn)
        if not o:
            continue
        if not r.get("opened"):
            c["not_opened"].append(dn)
            continue
        c["opened"] += 1
        fixed = False
        for x in r.get("differences", []):
            if x.get("item") != "person":
                continue
            old, new = [s.strip() for s in x["stored"].split("|")], [s.strip() for s in x["page"].split("|")]
            for p in o["people"]:
                if p["name"] == old[0] and new[0]:
                    p["name"] = new[0]
                    if len(new) > 2 and new[2]:
                        p["phone"], p["tel"] = new[2], tel_href(new[2])
                    fixed = True
        if fixed:
            c["changed"].append(dn)
            changes.append({"id": o["id"], "kind": "officer changed", "detail": "The staff page named a new information and complaints officer between the morning read and the afternoon read; the new name is shown.", "seen_on": r["page_url"]})
        elif not r.get("not_checked") and not r.get("unchecked"):
            c["all_items_match"] += 1
        o["second_read"] = True
    with open(os.path.join(R, "verify", "dao-fax.json"), encoding="utf-8") as f:
        for dn, n in json.load(f)["fax"].items():
            o = dao_by.get(dn)
            if o and not o["fax"] and not any(digits_of(p["number"]) == digits_of(n) for p in o["phones"]):
                o["fax"] = clean(n)
    b = by.get("daobara")
    if b:  # the page words this line as a WhatsApp number for complaints and information
        for p in b["phones"]:
            if "WhatsApp" in p["label"]:
                b["whatsapp"] = p["number"]

    # 2. district coordination committees: the committee's own footer, read with its list of local levels
    dcc_by = {o["district"]: o for o in offices if o["group"] == "District Coordination Committee"}

    def fill_dcc(o, k, page_url):
        ppl = []
        o["status"], o["phones"], o["emails"] = "live", [], []
        o["address"] = clean(k.get("address"))
        raw = re.sub(r"^\(\+९७७\)\s*-\s*", "", clean(k.get("phone")))   # the template prints (+977)- before the area code
        for n in [x.strip() for x in raw.split(",") if digits_of(x)]:
            o["phones"].append({"label": "", "number": n, "tel": tel_href(n)})
        for e in re.split(r"[,\s]+", clean(k.get("email"))):
            if e and MAIL_OK.match(e) and not BAD_EMAIL.search(e):
                o["emails"].append({"label": "", "email": e})
        fx = re.sub(r"^\(\+९७७\)\s*-\s*", "", clean(k.get("fax")))
        if fx and "@" not in fx and digits_of(fx):
            o["fax"] = fx

        def person(role, d):
            if not isinstance(d, dict) or not clean(d.get("name")):
                return
            em = clean(d.get("email"))
            if em and (BAD_EMAIL.search(em) or not MAIL_OK.match(em) or (role == "spokesperson" and PERSONAL_MAIL.search(em))):
                em = ""   # a committee member's personal address is left out, as for commission members
            ppl.append({"role": role, "role_as_written": ROLE_NE[role], "name": d["name"], "title": d.get("title"),
                        "phone": ", ".join(dict.fromkeys(x for x in (clean(d.get("phone")), clean(d.get("mobile"))) if x)), "email": em})
        person("information_officer", k.get("information_officer"))
        person("grievance_officer", k.get("grievance_officer"))
        person("spokesperson", k.get("spokesperson"))
        for x in k.get("other_officers") or []:
            if clean(x.get("heading")) == "प्रवक्ता":
                person("spokesperson", x)
        o["people"] = people_of({"people": ppl})
        o["latest_date_seen"] = clean(k.get("last_updated"))
        o["sources"] = [norm_url(page_url)]

    c = check["local_level_lists"] = {"pages": 0, "opened": 0, "rows_checked": 0, "rows_different": 0, "not_opened": []}
    lists = {}
    for r in load_lines("verify/dcc-*.jsonl"):   # a later try replaces an earlier one unless the earlier one opened and the later did not
        if r.get("opened") or not lists.get(r["district_en"], {}).get("opened"):
            lists[r["district_en"]] = r
    for r in lists.values():
        dn = same.get(r["district_en"], r["district_en"])
        c["pages"] += 1
        if not r.get("opened"):
            c["not_opened"].append(dn)
            continue
        c["opened"] += 1
        c["rows_checked"] += r.get("rows_stored") or 0
        c["rows_different"] += len(r.get("differences") or [])
        o, k = dcc_by.get(dn), r.get("dcc_contact") or {}
        if o and k:
            fill_dcc(o, k, r["page_url"])
            o["second_read"] = True
    # committees that had no entry or no contact: their own site, found by search where the district office links none
    dao_of = {o["district"]: o for o in offices if o["group"] == "District Administration Office"}
    for r in load_lines("verify/dccnew-*.jsonl"):
        dn, k = same.get(r["district_en"], r["district_en"]), r.get("dcc_contact") or {}
        if not r.get("opened") or not k or dn not in dao_of or not clean(r.get("dcc_site")).startswith("http"):
            continue
        site, o = norm_url(r["dcc_site"]), dcc_by.get(dn)
        if o is None:
            ne = dao_of[dn]["name_ne"].split(",")[-1].strip()
            o = linked_record("d-" + host_of(site).split(".")[0], "district", "District Coordination Committee",
                              "जिल्ला समन्वय समितिको कार्यालय, " + ne, "District Coordination Committee, " + dn, site, site, dao_of[dn]["province"], dn)
            o["found_via"] = "web search; the site opened on the read date"
            offices.append(o)
            by[o["id"]] = dcc_by[dn] = o
        elif host_of(o["website"]) != host_of(site):
            changes.append({"id": o["id"], "kind": "moved", "detail": "The address the district office links (" + o["website"] + ") did not open; the committee's current site is shown.", "seen_on": site})
            o["website"] = site
        fill_dcc(o, k, r.get("page_url") or site)
        if dn == "Sindhupalchok":
            o["note"] = (o["note"] + " The site writes the office phone with fewer digits than a Kathmandu Valley number has; it is copied as written.").strip()

    # 3. area and border administration offices: each office's own staff page
    idx = {}
    with open(os.path.join(R, "aao", "index.tsv"), encoding="utf-8") as f:
        for line in f:
            a = line.rstrip("\n").split("\t")
            if len(a) >= 2:
                idx[a[1]] = a[0]
    c = check["area_and_border_offices"] = {"pages": 0, "opened": 0, "not_opened": []}
    reads = {}
    for r in load_lines("aao/batch-*.jsonl"):   # a later try of the same page replaces an earlier one unless the earlier one opened
        if r.get("opened") or not reads.get(r["asked_url"], {}).get("opened"):
            reads[r["asked_url"]] = r
    for r in reads.values():
        o = by.get(idx.get(r["asked_url"]))
        if not o or o["id"] in AAO_DUPLICATE:
            continue
        c["pages"] += 1
        if not r.get("opened"):
            c["not_opened"].append(o["id"])
            o["note"] = (o["note"] + " The office's own site did not open on the read date.").strip()
            continue
        c["opened"] += 1
        r = dict(r)
        phones, seen_n = [], set()
        for p in r.get("phones") or []:
            if digits_of(p.get("number")) not in seen_n:
                seen_n.add(digits_of(p.get("number")))
                phones.append(p)
        fax = AAO_FAX.get(o["id"], "") or clean(r.get("fax"))
        m = FAX_LINE.match(clean(r.get("phones_as_written")).split(",")[-1].strip())
        if m and len(phones) >= 2 and not clean(phones[-1].get("label")) and digits_of(phones[-1]["number"]) == digits_of(m.group(2)):
            fax = clean(phones.pop()["number"])   # the unlabelled second footer line is the template's fax line
        r["phones"] = phones
        dao_record(o, r)
        o["fax"] = fax
        o["social"] = {k2: v for k2, v in o["social"].items() if not BAD_SOCIAL.search(v)}
        o["note"] = o["note"].replace("The staff page shows no Chief District Officer row.", "The staff page names no office head.")
    for dup, keep in AAO_DUPLICATE.items():
        if dup in by and keep in by:
            changes.append({"id": keep, "kind": "listed twice", "detail": "The Home Ministry's list shows this office a second time at " + by[dup]["website"] + ", which does not open; one record is kept.", "seen_on": "https://www.moha.gov.np/offices"})
            offices.remove(by.pop(dup))

    # 4. offices that merged or moved
    a, t = by.get("o-deoc"), by.get("o-ctrc")
    if a and t:
        a["id"], a["name_en"], a["name_en_source"] = "o-ocor", "Office of the Cooperative Registrar", "translation"
        for p in t["phones"]:
            a["phones"].append(dict(p, label=p["label"] or "ctrc.gov.np"))
        for e in t["emails"]:
            a["emails"].append(dict(e, label=e["label"] or "ctrc.gov.np"))
        a["formerly"] = ["सहकारी विभाग (deoc.gov.np)", "सहकारी प्रशिक्षण तथा अनुसन्धान केन्द्र (ctrc.gov.np)"]
        a["sources"] = list(dict.fromkeys(a["sources"] + t["sources"]))
        a["note"] = (a["note"] + " The Department of Cooperatives and the Cooperative Training and Research Centre now show one name, the Office of the Cooperative Registrar: deoc.gov.np forwards to ocor.gov.np, and ctrc.gov.np carries the same name.").strip()
        a["keywords"] = (a.get("keywords", "") + " department of cooperatives deoc ctrc सहकारी विभाग सहकारी प्रशिक्षण").strip()
        changes.append({"id": "o-ocor", "kind": "merged", "detail": "Department of Cooperatives (deoc.gov.np) and Cooperative Training and Research Centre (ctrc.gov.np) are shown as one office, the Office of the Cooperative Registrar, at ocor.gov.np.", "seen_on": "https://ocor.gov.np/"})
        offices.remove(t)
        by["o-ocor"] = a
    m = by.get("bagmati-moicla")
    if m and "moicla" in m["website"]:
        changes.append({"id": m["id"], "kind": "moved", "detail": "moicla.bagamati.gov.np forwards to moitlt.bagamati.gov.np; the new address is shown.", "seen_on": "https://moitlt.bagamati.gov.np/"})
        m["website"] = "https://moitlt.bagamati.gov.np/"
        m["name_en"], m["name_en_source"] = "Ministry of Industry, Tourism, Labour and Transport (Bagmati Province)", "translation"
    for o in offices:
        if "committee's current site" in o["note"]:
            changes.append({"id": o["id"], "kind": "moved", "detail": "The older address linked by the district office did not open; the committee's current site is shown.", "seen_on": o["website"]})
    for oid, listed in (("o-aitc", "कृषि सूचना तथा प्रशिक्षण केन्द्र"), ("o-npponepal", "प्लाण्ट क्वारेन्टिन एवं विषादी व्यवस्थापन केन्द्र")):
        o = by.get(oid)
        if o:
            o["formerly"] = [listed]
            o["keywords"] = (o.get("keywords", "") + " " + listed).strip()
            changes.append({"id": oid, "kind": "renamed", "detail": "The ministry's list still calls it " + listed + "; the office's own site names it " + o["name_ne"] + ", which is shown.", "seen_on": o["website"]})

    # 4b. read on 29 Dec 2026: local levels known by name only, sites that did not open, offices that closed or merged
    day2 = {}
    for r in load_lines("chrome/d29-*.jsonl"):
        if r.get("opened") or r["key"] not in day2:
            day2[r["key"]] = r
    for key, r in day2.items():
        o = by.get(key)
        if not o:
            continue
        if not r.get("opened"):
            if o["cat"] == "local":  # address found by search, page not readable
                o["website"], o["found_via"] = norm_url(r["website"]), "web search"
                o["note"] = "The address comes from a web search. The site shows a certificate warning, so nothing was read from it."
            elif o["status"] != "live":
                o["note"] = (o["note"] + " The site did not open on 29 December 2026.").strip()
            continue
        if o["cat"] == "local":
            r = second_day(dict(r))
            b = base(r, "local", o["group"], o["name_en"])
            for k in ("address", "phones", "fax", "toll_free", "emails", "people", "complaints", "whatsapp", "viber", "social", "latest_date_seen", "read_on"):
                o[k] = b[k]
            o["website"], o["status"] = norm_url(r.get("final_url") or r["website"]), "live"
            o["sources"], o["found_via"] = [o["website"]], "web search; the site opened on the read date"
            if clean(r.get("name_en")):
                o["name_en"], o["name_en_source"] = clean(r["name_en"]) + ", " + o["district"], "site"
            o["keywords"] = (o.get("keywords", "") + " " + clean(r.get("name_ne"))).strip()
    for o in offices:
        for p in o["phones"]:
            if p["number"] == "+९७७-०१-५००१०६":
                p["tel"] = ""  # one digit short on the site itself
    for oid, why in (("o-hetaudacement", "The address on the ministry's list now leads to an unrelated site, so no link is shown."),
                     ("o-monastery", "The office's site carried a stranger's message on 29 December 2026, so no link or contact is shown until it is repaired.")):
        o = by.get(oid)
        if o:
            page = (o["found_via"].split("linked from ")[-1] or "").strip()
            o.update(status="listed", website="", found_via="named on " + page, sources=[page], phones=[], emails=[], people=[], toll_free=[], social={}, complaints=[], address="",
                     fax="", whatsapp="", viber="", latest_date_seen="", note=why)
            changes.append({"id": oid, "kind": "link removed", "detail": why, "seen_on": page})
    if by.get("o-br-nepalembassy"):
        by["o-br-nepalembassy"]["note"] = "The embassy's site opened on 29 December 2026 but shows no phone or email."
    t = by.get("o-nepaltransit")
    n = by.get("o-nitdb")
    if t and n:
        t["formerly"] = ["नेपाल इन्टरमोडल यातायात विकास समिति (nitdb.gov.np)"]
        t["keywords"] = (t.get("keywords", "") + " intermodal nitdb इन्टरमोडल यातायात विकास समिति").strip()
        t["note"] = (t["note"] + " The Nepal Intermodal Transport Development Board was merged into this company by a government decision of 2083/4/20.").strip()
        changes.append({"id": "o-nepaltransit", "kind": "merged", "detail": "The Nepal Intermodal Transport Development Board was merged into Nepal Transit and Warehousing by a government decision of 2083/4/20, says its own notice of 22 Asoj 2083. Its separate record (o-nitdb) is gone.", "seen_on": "https://nitdb.gov.np/content/115/regarding-the-merger/"})
        offices.remove(n)
        by.pop("o-nitdb")
    for oid, detail, seen in (
            ("o-za-nepalembassy", "Embassy of Nepal, South Africa: its own notice of 20 Saun 2083 says all services stop from 31 August 2026 as the embassy closes. The record is taken off the list.", "https://za.nepalembassy.gov.np/content/20/notice-regarding-discontinuance-of-service/"),
            ("o-sf-nepalconsulate", "Consulate General of Nepal, San Francisco: its own notice is titled \"Notice on permanent closure of the Services of the Consulate General\" and its address no longer opens. The record is taken off the list.", "https://sf.nepalconsulate.gov.np/content/58/notice-regarding-closure-of-consulate-general-services/")):
        o = by.pop(oid, None)
        if o:
            offices.remove(o)
            changes.append({"id": oid, "kind": "closed", "detail": detail, "seen_on": seen})
    for oid, h in (("o-iedi", "iedi.gov.np"),):
        if oid in by:
            changes.append({"id": oid, "kind": "moved", "detail": "The older address says the official site has moved to " + h + ", which is shown.", "seen_on": by[oid]["website"]})
    if by.get("o-spc") and by["o-spc"]["status"] == "live":
        changes.append({"id": "o-spc", "kind": "renamed", "detail": "The ministry's list still calls it सुरक्षण मुद्रण विकास समिति; the office's own site names it " + by["o-spc"]["name_ne"] + ", which is shown.", "seen_on": by["o-spc"]["website"]})
        by["o-spc"]["formerly"] = ["सुरक्षण मुद्रण विकास समिति"]
        by["o-spc"]["keywords"] = (by["o-spc"].get("keywords", "") + " सुरक्षण मुद्रण विकास समिति").strip()

    # 4c. district-level offices of ministries and departments, from the parent bodies' own lists
    province_of = {o["district"]: o["province"] for o in offices if o["cat"] == "local" and o["district"]}
    dao = [o for o in offices if o["group"] == "District Administration Office"]
    district_ne = {o["district"]: re.sub(r"^जिल्ला प्रशासन कार्यालय,?\s*", "", o["name_ne"]).strip(" ,") for o in dao}
    area_of = {}  # the area code each district's administration office uses, such as 027
    for o in dao:
        for p in o["phones"]:
            d = digits_of(p["number"])
            if len(d) == 9 and d.startswith("0"):
                area_of.setdefault(o["district"], "01" if o["district"] in ("Kathmandu", "Lalitpur", "Bhaktapur") else d[:3])
    units.add_units(offices, changes, base, province_of, district_ne, area_of)
    by = {o["id"]: o for o in offices}
    # 4d. offices known from a list only, read on their own website since
    own_site.apply(by, changes, base, area_of, tel_href)

    # an office abroad: a number without its country code rings somewhere in Nepal, so it is shown without a link
    for o in offices:
        if re.search("nepalembassy|nepalconsulate|nepalmission", o["id"]):
            for p in o["phones"] + o["toll_free"] + o["people"]:
                p["tel"] = p["tel"] if p["tel"].startswith("+") else ""
    # a two or three digit extra beside a whole number is the end of a second line, not a number to dial
    for o in offices:
        if o["id"] == "d-dcckavre":
            for p in o["phones"]:
                p["tel"] = "" if p["tel"] == "247" else p["tel"]

    # 5. one card for every office: the same keys in the same order, empty where nothing is confirmed
    def who(o, role):
        if role == "office_head" and o["cat"] == "local":  # the chief administrative officer runs a local level's office
            for p in o["people"]:
                if "प्रमुख प्रशासकीय" in p["role_as_written"] or "chief administrative" in p["role_as_written"].lower():
                    return {"name": p["name"], "title": p["role_as_written"], "phone": p["phone"], "email": p["email"]}
        for p in o["people"]:
            if role in p["roles"]:
                return {"name": p["name"], "title": p["title"] or p["role_as_written"], "phone": p["phone"], "email": p["email"]}
        return {"name": "", "title": "", "phone": "", "email": ""}

    for o in offices:
        for p in o["people"]:   # a number the site prints twice in one cell is shown once
            parts = p["phone"].split()
            if len(parts) == 2 and parts[0] == parts[1]:
                p["phone"], p["tel"] = parts[0], tel_href(parts[0])
        o.setdefault("formerly", [])
        o.setdefault("second_read", False)
        g = dict(who(o, "grievance_officer"), url="")
        if not (g["name"] or g["phone"] or g["email"]):
            for k in o["complaints"]:
                if k["phone"] or k["email"] or k["url"]:
                    g = {"name": "", "title": k["label"], "phone": k["phone"], "email": k["email"], "url": k["url"]}
                    break
        else:
            g["url"] = next((k["url"] for k in o["complaints"] if k["url"]), "")
        place = ", ".join(x for x in (o["district"], (o["province"] + " Province") if o["province"] else "") if x)
        card = {
            "name": o["name_ne"], "name_en": o["name_en"], "kind": o["group"],
            "location": o["address"] or place, "location_from": "site" if o["address"] else ("list" if place else ""),
            "district": o["district"], "province": o["province"],
            "phone": " | ".join((p["label"] + ": " if p["label"] else "") + p["number"] for p in o["phones"][:3]),
            "toll_free": " | ".join((p["label"] + ": " if p["label"] and not re.search(r"टोल\s*-?\s*फ्री|toll", p["label"], re.I) else "") + p["number"] for p in o["toll_free"][:3]),
            "fax": o["fax"], "whatsapp": o["whatsapp"],
            "email": " | ".join(e["email"] for e in o["emails"][:3]),
            "website": o["website"],
            "office_head": who(o, "office_head"), "spokesperson": who(o, "spokesperson"),
            "information_officer": who(o, "information_officer"), "grievance": g,
            "status": o["status"], "source": (o["sources"][0] if o["sources"] else o["website"]), "read_on": o["read_on"],
        }
        lines = [o["name_ne"] + (" (" + o["name_en"] + ")" if o["name_en"] and o["name_en"] != o["name_ne"] else "")]
        if card["location"]:
            lines.append("ठेगाना: " + card["location"])
        for lab, key in (("फोन", "phone"), ("टोल फ्री", "toll_free"), ("फ्याक्स", "fax"), ("WhatsApp", "whatsapp"), ("इमेल", "email"), ("वेबसाइट", "website")):
            if card[key]:
                lines.append(lab + ": " + card[key])
        for lab, key in (("कार्यालय प्रमुख", "office_head"), ("प्रवक्ता", "spokesperson"), ("सूचना अधिकारी", "information_officer"), ("गुनासो", "grievance")):
            v = card[key]
            txt = ", ".join(x for x in (v["name"], v["phone"], v["email"], v.get("url", "")) if x)
            if txt:
                lines.append(lab + ": " + txt)
        lines.append("स्रोत: " + ("कार्यालयको आफ्नै वेबसाइट" if o["status"] == "live" else "आधिकारिक सूची") + ", " + o["read_on"].translate(str.maketrans("0123456789", "०१२३४५६७८९")) + " मा पढिएको। GovTech Nepal निर्देशिका")
        card["share_text"] = "\n".join(lines)
        o["card"] = card
    return offices, changes, check


def districts_index(offices):
    out = {}
    for o in offices:
        if not o["district"] or o["cat"] not in ("district", "local"):
            continue
        d = out.setdefault(o["district"], {"district": o["district"], "province": o["province"], "district_office": "", "coordination_committee": "",
                                           "area_and_border_offices": [], "local_levels": {"Metropolitan city": [], "Sub-metropolitan city": [], "Municipality": [], "Rural municipality": []}})
        d["province"] = d["province"] or o["province"]
        if o["group"] == "District Administration Office":
            d["district_office"] = o["id"]
        elif o["group"] == "District Coordination Committee":
            d["coordination_committee"] = o["id"]
        elif o["cat"] == "district":
            d["area_and_border_offices"].append(o["id"])
        elif o["group"] in d["local_levels"]:
            d["local_levels"][o["group"]].append(o["id"])
    return sorted(out.values(), key=lambda d: (d["province"], d["district"]))


def main():
    os.makedirs(OUT, exist_ok=True)
    offices, missing = build()
    for o in offices:
        o["website"] = LOCAL_SITE.get(o["id"], o["website"])
    offices, changes, check = finalize(offices)
    if missing:
        print("DISTRICT NAMES NOT MAPPED:", missing, file=sys.stderr)
    ids = [o["id"] for o in offices]
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    counts = {}
    for o in offices:
        c = counts.setdefault(o["cat"], {"total": 0, "live": 0, "listed": 0, "unconfirmed": 0})
        c["total"] += 1
        c[o["status"]] += 1
    meta = {
        "title": "Nepal Government Directory",
        "read_on": max(o["read_on"] for o in offices),
        "read_from": READ_ON,
        "groups": units.group_names(),  # English group name: [English, Nepali]
        "group_notes": units.group_notes(),
        "counts": counts,
        "total": len(offices),
        "people": sum(len(o["people"]) for o in offices),
        "second_read": check,
        "card_format": ["name", "name_en", "kind", "location", "location_from", "district", "province", "phone", "toll_free", "fax", "whatsapp", "email", "website",
                        "office_head", "spokesperson", "information_officer", "grievance", "status", "source", "read_on", "share_text"],
        "numbers": sum(len(o["phones"]) + len(o["toll_free"]) + sum(1 for p in o["people"] if p["phone"]) for o in offices),
        "method": "Contacts come from the office's own website where it opened on the read date, and otherwise from an official list named with the entry. An office is matched when its own site was read and nothing on its card comes from a list.",
    }
    # the card of every office lives in its own file, so directory.json keeps its size
    cards = [dict({"id": o["id"], "category": o["cat"]}, **o.pop("card")) for o in offices]
    with open(os.path.join(OUT, "cards.json"), "w", encoding="utf-8") as f:
        json.dump({"read_on": meta["read_on"], "format": ["id", "category"] + meta["card_format"], "cards": cards}, f, ensure_ascii=False, indent=0)
    with open(os.path.join(OUT, "directory.json"), "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "offices": offices}, f, ensure_ascii=False, indent=1)
    for o, k in zip(offices, cards):
        o["card"] = k
    with open(os.path.join(OUT, "changes.json"), "w", encoding="utf-8") as f:
        json.dump({"read_on": meta["read_on"], "changes": changes}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "districts.json"), "w", encoding="utf-8") as f:
        json.dump({"read_on": meta["read_on"], "districts": districts_index(offices)}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "cards.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        roles = ("office_head", "spokesperson", "information_officer", "grievance")
        w.writerow(["id", "category", "name", "name_en", "kind", "location", "district", "province", "phone", "toll_free", "fax", "whatsapp", "email", "website"]
                   + [r + "_" + k for r in roles for k in ("name", "title", "phone", "email")] + ["grievance_url", "status", "source", "read_on"])
        for o in offices:
            k = o["card"]
            w.writerow([o["id"], o["cat"]] + [k[x] for x in ("name", "name_en", "kind", "location", "district", "province", "phone", "toll_free", "fax", "whatsapp", "email", "website")]
                       + [k[r][x] for r in roles for x in ("name", "title", "phone", "email")] + [k["grievance"]["url"], k["status"], k["source"], k["read_on"]])
    # CSV exports
    with open(os.path.join(OUT, "offices.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "category", "group", "name_ne", "name_en", "name_en_source", "province", "district", "website", "status",
                    "address", "phones", "toll_free", "fax", "emails", "whatsapp", "viber", "facebook", "x", "youtube", "instagram",
                    "tiktok", "linkedin", "complaint_channels", "read_on", "sources", "note"])
        for o in offices:
            s = o["social"]
            w.writerow([o["id"], o["cat"], o["group"], o["name_ne"], o["name_en"], o["name_en_source"], o["province"], o["district"],
                        o["website"], o["status"], o["address"],
                        " | ".join((p["label"] + ": " if p["label"] else "") + p["number"] for p in o["phones"]),
                        " | ".join((p["label"] + ": " if p["label"] else "") + p["number"] for p in o["toll_free"]),
                        o["fax"], " | ".join(e["email"] for e in o["emails"]), o["whatsapp"], o["viber"],
                        s.get("facebook", ""), s.get("x", ""), s.get("youtube", ""), s.get("instagram", ""), s.get("tiktok", ""),
                        s.get("linkedin", ""),
                        " | ".join(" ".join(x for x in (c["label"], c["url"], c["phone"], c["email"]) if x) for c in o["complaints"]),
                        o["read_on"], " | ".join(o["sources"]), o["note"]])
    with open(os.path.join(OUT, "people.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["office_id", "office_ne", "office_en", "roles", "role_as_written", "name", "title", "phone", "email", "read_on", "source"])
        for o in offices:
            for p in o["people"]:
                w.writerow([o["id"], o["name_ne"], o["name_en"], ", ".join(p["roles"]), p["role_as_written"], p["name"], p["title"],
                            p["phone"], p["email"], o["read_on"], o["sources"][0] if o["sources"] else o["website"]])
    with open(os.path.join(OUT, "phones.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["office_id", "office_ne", "office_en", "category", "province", "line", "number", "kind", "read_on"])
        for o in offices:
            for p in o["toll_free"]:
                w.writerow([o["id"], o["name_ne"], o["name_en"], o["cat"], o["province"], p["label"], p["number"], "hotline", o["read_on"]])
            for p in o["phones"]:
                w.writerow([o["id"], o["name_ne"], o["name_en"], o["cat"], o["province"], p["label"], p["number"], "office", o["read_on"]])
            for p in o["people"]:
                if p["phone"]:
                    w.writerow([o["id"], o["name_ne"], o["name_en"], o["cat"], o["province"], p["role_as_written"] + ": " + p["name"],
                                p["phone"], "officer", o["read_on"]])
    print(json.dumps(meta, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
