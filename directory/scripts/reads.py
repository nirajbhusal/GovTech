"""Second reading of offices that were known from an official list only (29 Dec 2026 on).

data/research/local/read-2026-12-29.jsonl        one line per office whose own website was read
data/research/local/read-2026-12-30.jsonl        offices read again after a visitor sent a correction; this reading replaces the earlier one
data/research/local/english-names.csv            English names of local levels whose site shows none, from official lists
data/research/local/not-opened-2026-12-29.jsonl  the ones that did not open, with the reason
The office's own site wins over the list. What the site does not show stays from the list, and the card says so.
"""
import csv, json, os, re
import units

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "research", "local")
OLD_COPY = {"lg-netrawatimun"}  # the page that opened was years old and showed no contacts
NOT_OWN = {"koshi-ocmcm"}  # read on another office's page
ELECTED = re.compile(r"वडा|सदस्य|अध्यक्ष|मेयर|उपप्रमुख")
WHY = {
    "certificate": "The office's site showed a certificate warning on 29 December 2026, so nothing was read from it.",
    "address": "The address on the official list did not lead to a site on 29 December 2026.",
    "404": "The address on the official list showed an error page on 29 December 2026.",
    "limit": "The office's site was over its limit on 29 December 2026.",
    "old": "Only an old copy of the office's site could be read, so nothing was taken from it.",
    "no": "The office's site did not open on 29 December 2026.",
}


def lines(name):
    p = os.path.join(R, name)
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()] if os.path.exists(p) else []


def broken(n):
    """A mobile with a digit too many or too few, or a landline that is not a whole number."""
    d = units.digits(n)
    if len(d) > 13 and re.search(r"[,/]", n):
        return False
    return bool(d) and ((d[:2] in ("97", "98") and len(d) in (8, 9, 11, 12) and not d.startswith("977")) or (len(d) == 8 and d[0] == "0"))


def tail(n):
    return units.digits(n)[-6:]


def tidy(n, area):
    """One kind of digits in one number, a lost first zero put back when it fits the district's own area code."""
    n = n.strip(" /,;")
    if re.search(r"[0-9]", n) and re.search(r"[०-९]", n):
        n = n.translate(units.DEV)
    d = units.digits(n)
    if len(d) == 8 and area and d[0] != "0" and ("0" + d).startswith(area):
        return units.good_number(n, area)
    return n


def apply(by, changes, base, area_of, tel_href):
    left_out = []
    for o in by.values():  # the lists' own numbers: a label written inside the number, a lost first zero
        if o["cat"] == "local" and o["status"] == "listed":
            for p in o["phones"]:
                m = re.match(r"^([^\d०-९+(]+)([\d०-९].*)$", p["number"])
                if m and not p["label"]:
                    p["label"], p["number"] = m.group(1).strip(" .:"), m.group(2)
                p["number"] = tidy(p["number"], area_of.get(o["district"], ""))
                p["tel"] = tel_href(p["number"])
    again = {r["key"]: r for r in lines("read-2026-12-30.jsonl")}
    for r in [x for x in lines("read-2026-12-29.jsonl") if x["key"] not in again] + list(again.values()):
        o = by.get(r["key"])
        if not o or o["status"] == "live" or r["key"] in OLD_COPY:
            continue
        elected = {units.digits(x)[-10:] for x in r["elected_phones"] if units.digits(x)}
        r = dict(r)
        area = area_of.get(o["district"], "")
        phones = []
        two = [[a, re.sub(r"^([\d०-९]{3}-[\d०-९]{6})-([\d०-९]{6})$", r"\1/\2", b or "")] for a, b in r["phones"]]
        for a, b in units.split_numbers(two):
            a = {"सूचना अधिकारी मो.नं": "सूचना अधिकारी"}.get(a, a)
            m = re.match(r"^([^\d०-९+(]+)([\d०-९].*)$", b)
            if m:  # "प्र.प्र.अ.98..." : the words before the number are its label
                a, b = a or m.group(1).strip(" .:"), m.group(2)
            b = tidy(b, area)
            d = units.digits(b)
            if d[-10:] in elected and d.startswith(("98", "97", "96")):
                continue  # the mayor's or chair's own mobile, printed in the header
            if broken(b):
                left_out.append({"id": o["id"], "written": b})
                continue
            phones.append([a, b])
        r["phones"] = phones
        staff = []
        for name, post, phone, email in r["staff"]:
            if ELECTED.search(post) and "प्रशासकीय" not in post:
                continue
            post = post.replace("सूचना/", "सूचना अधिकारी/") if "सूचना/गुनासो" in post else post
            if broken(phone):
                left_out.append({"id": o["id"], "written": phone})
                phone = ""
            if units.JUNK_MAIL.search(email or ""):
                email = ""
            staff.append([name, post, phone, email])
        r["staff"] = staff
        r["emails"] = [e for e in r["emails"] if e.count("@") == 1]
        r["complaint_links"] = [[a, u] for a, u in r["complaint_links"] if not re.fullmatch(r"https?://[^/]+/?", u or "") or "gunaso" in u]
        if r["note"] and re.search(r"spelling|two @|written|letter", r["note"]):
            r["note"] = ""  # a slip on the page, not something a caller needs
        if not (phones or r["emails"] or any(x[2] or x[3] or x[0] for x in staff)):
            o["note"] = (o["note"] + " The office's site opened on 29 December 2026 but shows no phone, email or officer, so the contacts here are the official list's.").strip()
            continue  # nothing on the site to match with
        lst = {"key": r["key"], "name_ne": o["name_ne"], "website": r["url"] if r["key"] in again else o["website"], "listed_phones": [[p["label"], p["number"]] for p in o["phones"]],
               "listed_emails": [e["email"] for e in o["emails"]], "source": (o["sources"] or [""])[0]}
        rec, note = units.raw(lst, r, True, "", [])
        rec["fax"] = "" if broken(rec["fax"]) else rec["fax"]
        n = base(rec, o["cat"], o["group"], o["name_en"])
        old_p, old_e = [p["number"] for p in o["phones"]], [e["email"] for e in o["emails"]]
        for k in ("address", "phones", "fax", "toll_free", "emails", "people", "complaints", "whatsapp", "viber", "social", "latest_date_seen", "read_on"):
            o[k] = n[k]
        if r["key"] in again:
            o["read_on"] = "2026-12-30"
        new_p = {tail(p["number"]) for p in o["phones"]}
        gone = [x for x in old_p if tail(x) not in new_p]
        if gone and r["phones"]:
            changes.append({"id": o["id"], "kind": "phone changed", "detail": "The official list has " + ", ".join(dict.fromkeys("an older mobile number" if units.digits(x)[-10:-8] in ("98", "97", "96") and len(units.digits(x)) >= 10 else x for x in gone)) + "; the office's own site shows " + ", ".join(p["number"] for p in o["phones"]) + ", which is on the card.", "seen_on": n["website"]})
        gone = [x for x in old_e if x.lower() not in {e["email"].lower() for e in o["emails"]}]
        if gone and r["emails"]:
            changes.append({"id": o["id"], "kind": "email changed", "detail": "The official list has " + ", ".join(gone) + "; the office's own site shows " + ", ".join(e["email"] for e in o["emails"]) + ", which is on the card.", "seen_on": n["website"]})
        o["website"], o["status"], o["second_read"] = n["website"], "live", True
        o["sources"] = [n["website"]]
        en = re.sub(r"Muncipality|Municpality", "Municipality", (r["name_en"] or r["title"]).split("|")[0].strip())
        en = en.title() if en == en.lower() else en
        if "गाउँपालिका" in o["name_ne"] and "municipality" in en.lower() and "rural" not in en.lower():
            en = re.sub(r"Municipality", "Rural Municipality", en, flags=re.I)  # the site's English title drops the word
        if o["name_en_source"] == "translation" and re.fullmatch(r"[A-Za-z .,'()-]{6,70}", en) and re.search(r"municipality|metropolitan|palika|office|trust", en, re.I):
            o["name_en"], o["name_en_source"] = en.strip(" ,") + (", " + o["district"] if o["cat"] == "local" and o["district"] and "etropolitan" not in o["group"] and not re.search(r"\b" + o["district"] + r"\b", en, re.I) else ""), "site"
        o["name_en"] = re.sub(r"\b(\w+) \1\b", r"\1", o["name_en"])  # "Gaunpalika Gaunpalika"
        note = note.replace("comes from the parent office's list", "comes from the official list").replace("come from the parent office's list", "come from the official list")
        o["note"] = (n["note"] + " " + note).strip()
        o["keywords"] = (o.get("keywords", "") + " " + units.re.sub(r"\s+", " ", r["name_ne"] + " " + r["title"])).strip()
    for f in lines("not-opened-2026-12-29.jsonl"):
        o = by.get(f["key"])
        if o and f["key"] not in again and o["status"] != "live" and "29 December" not in o["note"] and "certificate warning" not in o["note"]:
            o["note"] = (o["note"] + " " + WHY[f["why"]]).strip()
    # a local level without an English name of its own: the federal affairs ministry's list, matched by Nepali name, kind and district
    with open(os.path.join(R, "english-names.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            o = by.get(r["id"])
            if o and o["name_en_source"] == "translation":
                if (o["name_ne"], o["district"], o["group"]) != (r["name_ne"], r["district"], r["kind"]):
                    raise SystemExit(f"english-names.csv no longer fits {o['id']}: {o['name_ne']}, {o['district']}, {o['group']}")
                o["name_en"], o["name_en_source"] = r["name_en"] + ("" if "etropolitan" in o["group"] or re.search(r"\b" + o["district"] + r"\b", r["name_en"]) else ", " + o["district"]), "list"
    for oid, en in (("o-dofe", "Department of Foreign Employment"), ("o-fmtc", "Food Management and Trading Company Limited")):
        if oid in by:
            by[oid]["name_en"] = en  # the site's own title has a slip, or is all in capitals
    for oid in ("lg-aathbiskotmun", "iro-large-taxpayers", "iro-medium-taxpayers"):
        for q in (by[oid]["people"] if oid in by else []):  # a chief tax or education officer under the office's own head
            if "office_head" in q["roles"] and not re.search("प्रशास|प्रसाश", q["role_as_written"]):
                q["roles"] = [x for x in q["roles"] if x != "office_head"] or ["grievance_officer"]
    if "hos-tanahun" in by:
        by["hos-tanahun"]["read_on"] = "2026-12-29"  # opened again that day: phone, email and both officers are the same
    for o in by.values():
        # matched: read on the office's own site, and nothing on the card comes from a list
        o["matched"] = bool(o["status"] == "live" and o["id"] not in NOT_OWN and "official list" not in o["note"] and "parent office's list" not in o["note"]
                            and (o["phones"] or o["emails"] or o["people"] or o["toll_free"]))
    with open(os.path.join(R, "numbers-left-out.json"), "w", encoding="utf-8") as f:
        json.dump(left_out, f, ensure_ascii=False, indent=1)
