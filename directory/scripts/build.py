#!/usr/bin/env python3
"""Build the static directory page from data/directory.json (Python 3, no dependencies).

    python3 scripts/build.py            -> writes index.html next to directory.css / directory.js

Every office card is written into the HTML itself, so the page reads without JavaScript;
directory.js only adds search, filters and the phone list switch.
"""
import html, json, os, re
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = "https://govtechnepal.github.io/ne"  # the landing page address NB gave on 28 Dec 2026
GITHUB = "https://github.com/nirajbhusal/GovTech"
DEV = str.maketrans("०१२३४५६७८९", "0123456789")
E = lambda s: html.escape(s or "", quote=True)

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def nice_date(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]} {y}"


ARTIFACT = "--artifact" in __import__("sys").argv  # private preview copy: same page, plus the preview host's search tag
TITLE = "Nepal Government Directory" if ARTIFACT else "Nepal Government Directory · GovTech Nepal"
SEARCH_META = ('<meta name="claude:search" content="A searchable directory of Nepal government offices: federal ministries, commissions, authorities, '
               'provinces, district offices and cities. Each card shows the website, phone numbers, spokesperson, information officer, complaint channel '
               'and social media links, and a phone list view puts every number in one table. Navy and crimson GovTech Nepal design, Nepali and English names.">\n'
               if ARTIFACT else "")
INLINE_ICONS = "--inline-icons" in __import__("sys").argv  # only for print previews; the page itself uses one shared sprite
_SYMBOLS = {}


def svg(inner, cls="i"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{inner}</svg>')


def sprite_ref(name):
    return f'<svg class="i" aria-hidden="true" focusable="false"><use href="#i-{name}"/></svg>'


ICON = {
    # categories
    "federal": svg('<path d="M3 9.5 12 4l9 5.5"/><path d="M5 10v8M9.5 10v8M14.5 10v8M19 10v8"/><path d="M3 20.5h18"/><path d="M12 4V2.2h2.6"/>'),
    "commission": svg('<path d="M12 3v18M7 21h10"/><path d="M5 7h14"/><path d="M5 7l-2.5 6a2.6 2.6 0 0 0 5 0L5 7zM19 7l-2.5 6a2.6 2.6 0 0 0 5 0L19 7z"/>'),
    "authority": svg('<path d="M12 3l8 3v5.5c0 4.6-3.2 8-8 9.5-4.8-1.5-8-4.9-8-9.5V6l8-3z"/><path d="M8.8 12.2l2.2 2.2 4.2-4.6"/>'),
    "province": svg('<path d="M9 4 3.5 6.2v13.6L9 17.6l6 2.2 5.5-2.2V4L15 6.2 9 4z"/><path d="M9 4v13.6M15 6.2v13.6"/>'),
    "district": svg('<path d="M12 21s6.5-5.6 6.5-11A6.5 6.5 0 0 0 5.500 10c0 5.4 6.5 11 6.5 11z"/><circle cx="12" cy="10" r="2.4"/>'),
    "local": svg('<path d="M3.5 20.500h17"/><path d="M5.500 20.500V9.500l5-2.500v13.500"/><path d="M10.500 20.500V4.500l8 3v13"/><path d="M13.500 10h2M13.500 13.500h2M13.500 17h2M7.500 12.500h.6M7.500 16h.6"/>'),
    # fields
    "globe": svg('<circle cx="12" cy="12" r="8.500"/><path d="M3.500 12h17M12 3.500c2.600 2.400 2.600 14.600 0 17M12 3.500c-2.600 2.400-2.600 14.600 0 17"/>'),
    "phone": svg('<path d="M6.200 3.800h3l1.400 4-2 1.500a11 11 0 0 0 6.100 6.100l1.500-2 4 1.400v3a1.800 1.800 0 0 1-2 1.800A15.600 15.600 0 0 1 4.400 5.800a1.800 1.800 0 0 1 1.800-2z"/>'),
    "mail": svg('<rect x="3.500" y="5.500" width="17" height="13" rx="2.200"/><path d="M4 7l8 6 8-6"/>'),
    "pin": svg('<path d="M12 21s6.500-5.600 6.500-11a6.500 6.500 0 0 0-13 0c0 5.400 6.500 11 6.500 11z"/><circle cx="12" cy="10" r="2.400"/>'),
    "megaphone": svg('<path d="M4 10v4h3l7 4V6l-7 4H4z"/><path d="M17.500 9.500a4 4 0 0 1 0 5"/><path d="M7.500 14.500 9 19"/>'),
    "info": svg('<circle cx="12" cy="12" r="8.500"/><path d="M12 11v5"/><path d="M12 7.800v.2"/>'),
    "chat": svg('<path d="M4.500 5.500h15v10h-8l-4.500 3.500v-3.500h-2.500z"/><path d="M8.500 9.500h7M8.500 12.500h4.500"/>'),
    "user": svg('<circle cx="12" cy="8.500" r="3.500"/><path d="M5 20a7 7 0 0 1 14 0"/>'),
    "search": svg('<circle cx="11" cy="11" r="6.500"/><path d="m20 20-4.200-4.200"/>'),
    "check": svg('<path d="m5 12.500 4.500 4.500L19 7.500"/>'),
    "list": svg('<path d="M8 6.500h12M8 12h12M8 17.500h12"/><path d="M4 6.500h.2M4 12h.2M4 17.500h.2"/>'),
    "alert": svg('<path d="M12 4 3 19.500h18L12 4z"/><path d="M12 10v4.500"/><path d="M12 17v.2"/>'),
    "ext": svg('<path d="M9 6.500H6.500v11h11V15"/><path d="M13 5.500h5.500V11"/><path d="m18.500 5.500-7 7"/>'),
    "moon": svg('<path d="M20 14.500A8 8 0 1 1 9.500 4a6.500 6.500 0 0 0 10.500 10.500z"/>'),
    "p-app": svg('<rect x="7" y="2.5" width="10" height="19" rx="2.2"/><rect x="9.5" y="7" width="5" height="4.5" rx=".8"/><path d="M9.5 14.5h5M11 18.5h2"/>'),
    "p-passport": svg('<rect x="5.5" y="3" width="13" height="18" rx="2"/><circle cx="12" cy="10" r="3.4"/><path d="M8.6 10h6.8M12 6.6c1.3 1.2 1.3 5.6 0 6.8M12 6.6c-1.3 1.2-1.3 5.6 0 6.8M9 17h6"/>'),
    "p-licence": svg('<rect x="3" y="6" width="18" height="12" rx="2"/><circle cx="8.5" cy="11" r="1.8"/><path d="M5.8 15.5a2.8 2.8 0 0 1 5.4 0M14 10h4M14 13.5h4"/>'),
    "p-tax": svg('<path d="M6.5 3h11v18l-2.7-1.6L12 21l-2.8-1.6L6.5 21V3z"/><path d="m9.5 13.5 5-5"/><path d="M9.7 8.7h.1M14.2 13.3h.1"/>'),
    "p-land": svg('<path d="M3.5 18.5 7 8l5 2.5L16.5 6l4 12.5h-17z"/><path d="M7 8l2.5 10.5M12 10.5l1.5 8M16.5 6 15 18.5"/>'),
    "p-pay": svg('<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><path d="M14 14h2.5v2.5M20 14v6h-3.5M14 20v-1"/>'),
    "p-other": svg('<circle cx="12" cy="12" r="8.5"/><path d="M12 8v8M8 12h8"/>'),
    "thumb": svg('<path d="M7.5 11v9H4.500v-9h3z"/><path d="M7.5 11l3.500-7a2 2 0 0 1 2.500 2.200L13 10h5.300a1.800 1.800 0 0 1 1.700 2.300l-1.800 6.200a2 2 0 0 1-1.900 1.500H7.5"/>'),
    "download": svg('<path d="M12 4v11"/><path d="m7.500 11 4.500 4.500 4.500-4.500"/><path d="M5 19.500h14"/>'),
}
# tidy the path numbers written above with padded decimals
ICON["office"] = ICON["authority"]
ICON = {k: re.sub(r"(\d)\.(\d)00\b", r"\1.\2", v) for k, v in ICON.items()}
SPRITE = ('<svg xmlns="http://www.w3.org/2000/svg" style="position:absolute;width:0;height:0;overflow:hidden" aria-hidden="true">'
          + "".join('<symbol id="i-%s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
                    'stroke-linejoin="round">%s</symbol>' % (k, re.search(r">(.*)</svg>", v).group(1)) for k, v in ICON.items()) + "</svg>")
if not INLINE_ICONS:
    ICON = {k: sprite_ref(k) for k in ICON}

MARK = ('<svg class="mark" viewBox="0 0 64 64" width="40" height="40" aria-hidden="true"><rect width="64" height="64" rx="14" fill="#003893"/>'
        '<g fill="none" stroke="#F7F5F0" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"><path d="M11 17 H53"/><path d="M45 17 V50"/>'
        '<path d="M19 17 C29 19 33 29 31 37 C29.5 43.5 23 46.5 18.5 42.5"/></g><circle cx="18" cy="40.5" r="4.03" fill="#DC143C"/></svg>')

CATS = [
    ("federal", "Federal", "संघ", "Federal government", "President, Prime Minister's Office, the 17 ministries, Parliament and the courts."),
    ("commission", "Commissions", "आयोग", "Commissions and constitutional bodies", "Lok Sewa, Election Commission, CIAA and the other constitutional and national commissions."),
    ("authority", "Authorities", "प्राधिकरण", "Authorities, regulators and services", "Nepal Rastra Bank, SEBON, other regulators, funds, and the departments people contact most."),
    ("office", "Departments", "विभाग", "Departments and offices", "Departments, offices, boards, companies and missions abroad. A group named Under a ministry comes from that ministry's own list of its bodies. A group named Linked by comes from links on a home page, which does not always mean the office works under that ministry."),
    ("province", "Provinces", "प्रदेश", "Provincial governments", "Chief Minister's Office, ministries, assembly and public service commission of each of the seven provinces."),
    ("district", "Districts", "जिल्ला", "District offices", "The 77 District Administration Offices, each read on its own site, with the coordination committees and area offices they link. Grouped by province."),
    ("local", "Local", "स्थानीय तह", "Local governments", "All 753 metropolitan cities, municipalities and rural municipalities. Larger cities were read on their own sites. The rest come from official lists: Bagmati and Koshi provinces, district coordination committees and district offices, with the phone and email those lists give."),
]
CAT_WORDS = {"office": "department office विभाग कार्यालय", "federal": "federal संघ", "commission": "commission आयोग", "authority": "authority regulator प्राधिकरण", "province": "province provincial प्रदेश",
             "district": "district जिल्ला dao cdo", "local": "local city municipality नगरपालिका स्थानीय"}
PROVINCES = ["Koshi", "Madhesh", "Bagmati", "Gandaki", "Lumbini", "Karnali", "Sudurpashchim"]
PROVINCE_NE = {"Koshi": "कोशी", "Madhesh": "मधेश", "Bagmati": "बागमती", "Gandaki": "गण्डकी", "Lumbini": "लुम्बिनी",
               "Karnali": "कर्णाली", "Sudurpashchim": "सुदूरपश्चिम"}
GROUP_ORDER = {
    "federal": ["Head of state", "Prime Minister's Office", "Ministry", "Federal Parliament", "Judiciary and law"],
    "commission": ["Constitutional body", "Other commission"],
    "authority": ["Regulator", "Authority and board", "Fund", "Public utility and company", "Department and service"],
    "province": ["Chief Minister's Office", "Provincial ministry", "Provincial Assembly", "Provincial Public Service Commission", "Province Head's Office"],
    "local": ["Metropolitan city", "Sub-metropolitan city", "City (type not confirmed)", "Municipality", "Rural municipality"],
}
GROUP_PLURAL = {"Ministry": "Ministries", "Constitutional body": "Constitutional bodies", "Other commission": "Other commissions and central bodies",
                "Regulator": "Regulators", "Authority and board": "Authorities and boards", "Fund": "Funds",
                "Public utility and company": "Public utilities and companies", "Department and service": "Departments and services",
                "Metropolitan city": "Metropolitan cities", "Sub-metropolitan city": "Sub-metropolitan cities",
                "City (type not confirmed)": "Cities whose site did not open"}
ROLE = {"spokesperson": ("Spokesperson", "megaphone"), "assistant_spokesperson": ("Assistant spokesperson", "megaphone"),
        "information_officer": ("Information officer", "info"), "grievance_officer": ("Complaints officer", "chat"), "other": ("Focal person", "user"),
        "office_head": ("Chief District Officer", "user")}
SOCIAL = [("facebook", "Facebook"), ("x", "X"), ("youtube", "YouTube"), ("instagram", "Instagram"), ("tiktok", "TikTok"),
          ("linkedin", "LinkedIn"), ("telegram", "Telegram")]
STATUS = {"live": ("Read live", "check"), "listed": ("From official list", "list"), "unconfirmed": ("Not confirmed", "alert")}


def host(u):
    try:
        h = urlparse(u).netloc
        return h[4:] if h.startswith("www.") else h
    except Exception:
        return u


def safe_href(u):
    return u if re.match(r"^https?://", u or "") else ""


def tel(p):
    num = E(p["number"])
    return f'<a href="tel:{E(p["tel"])}">{num}</a>' if p.get("tel") else num


def wa_href(v):
    if re.match(r"^https://wa\.me/\d+", v or ""):
        return re.match(r"^https://wa\.me/\d+", v).group(0)
    d = re.sub(r"\D", "", (v or "").translate(DEV))
    if len(d) == 10 and d.startswith("9"):
        return "https://wa.me/977" + d
    return ""


def viber_text(v):
    m = re.search(r"number=(\d+)", v or "")
    return "+" + m.group(1) if m else (v or "")


def card(o, read_on):
    st_label, st_icon = STATUS[o["status"]]
    tr = "" if o["name_en_source"] == "site" or not o["name_en"] else '<abbr class="tr" title="Unofficial English translation. The office\'s site shows no English name.">*</abbr>'
    parts = []
    w = safe_href(o["website"])
    if w:
        parts.append(f'<p class="line web">{ICON["globe"]}<a href="{E(w)}" rel="noopener nofollow" target="_blank">{E(host(w))}</a></p>')
    if o["status"] == "unconfirmed":
        parts.append('<p class="why">This site did not open, so the address comes from a web search and no contact is shown yet.</p>')
    if o["status"] == "listed" and not w:
        src = re.sub(r"^named on ", "", o["found_via"])
        parts.append(f'<p class="why">Named on <a href="{E(safe_href(src))}" rel="noopener nofollow" target="_blank">{E(host(src))}</a>. Its website and contact are not confirmed yet.</p>')
    elif o["status"] == "listed" and o["found_via"].startswith("web search"):
        parts.append('<p class="why">The site opened on the read date. Its contacts have not been read yet.</p>')
    elif o["status"] == "listed" and not (o["phones"] or o["emails"]):
        src = re.sub(r"^(linked from|listed on) ", "", o["found_via"])
        parts.append(f'<p class="why">Address as linked by <a href="{E(safe_href(src))}" rel="noopener nofollow" target="_blank">{E(host(src))}</a>. The office\'s own site has not been read yet.</p>')
    if o["status"] == "listed" and (o["phones"] or o["emails"]):
        src = re.sub(r"^(linked from|listed on) ", "", o["found_via"])
        parts.append(f'<p class="why">Address and contact as listed by <a href="{E(safe_href(src))}" rel="noopener nofollow" target="_blank">{E(host(src))}</a>. The office\'s own site has not been read yet.</p>')
    if o["toll_free"]:
        chips = "".join(f'<li>{ICON["phone"]}<span><b>{tel(p)}</b>{(" <i>" + E(p["label"]) + "</i>") if p["label"] else ""}</span></li>' for p in o["toll_free"])
        parts.append(f'<ul class="hot" aria-label="Hotlines">{chips}</ul>')
    if o["address"]:
        parts.append(f'<p class="line">{ICON["pin"]}<span>{E(o["address"])}</span></p>')
    def lines(items, render, icon, word):
        """A short list; past four entries the rest folds under a 'show all' line that needs no script."""
        head = "".join(render(x) for x in items[:4])
        rest = items[4:]
        more = (f'<details class="more"><summary>Show all {len(items)} {word}</summary><ul class="phones">{"".join(render(x) for x in rest)}</ul></details>'
                if rest else "")
        return f'<div class="line">{ICON[icon]}<div class="lw"><ul class="phones">{head}</ul>{more}</div></div>'

    if o["phones"]:
        parts.append(lines(o["phones"], lambda p: f'<li>{("<i>" + E(p["label"]) + "</i> ") if p["label"] else ""}{tel(p)}</li>', "phone", "phone lines"))
    if o["fax"]:
        parts.append(f'<p class="line sub"><span class="k">Fax</span><span>{E(o["fax"])}</span></p>')
    if o["emails"]:
        parts.append(lines(o["emails"], lambda e: f'<li>{("<i>" + E(e["label"]) + "</i> ") if e["label"] else ""}<a href="mailto:{E(e["email"])}">{E(e["email"])}</a></li>', "mail", "email addresses"))
    if o["people"]:
        ps = []
        for p in o["people"]:
            role = next((r for r in p["roles"] if r != "other"), "other")
            label, icon = ROLE[role]
            tags = "".join(f'<span class="tag t-{r}">{E(ROLE[r][0])}</span>' for r in p["roles"])
            bits = []
            if p["phone"]:
                bits.append(f'<span>{ICON["phone"]}{tel({"number": p["phone"], "tel": p["tel"]})}</span>')
            if p["email"]:
                bits.append(f'<span>{ICON["mail"]}<a href="mailto:{E(p["email"])}">{E(p["email"])}</a></span>')
            written = E(p["role_as_written"])
            title = f' <span class="pt">{E(p["title"])}</span>' if p["title"] and p["title"] not in p["role_as_written"] else ""
            ps.append(f'<li class="person"><div class="ptop">{ICON[icon]}<div><b>{E(p["name"]) or "Name not shown on the site"}</b>{title}'
                      f'<div class="prole">{tags}<span class="aw">{written}</span></div></div></div>'
                      f'<div class="pc">{"".join(bits)}</div></li>')
        parts.append(f'<ul class="people">{"".join(ps)}</ul>')
    if o["complaints"] or o["whatsapp"] or o["viber"]:
        rows = []
        for c in o["complaints"]:
            t = []
            if c["url"] and safe_href(c["url"]):
                t.append(f'<a href="{E(c["url"])}" rel="noopener nofollow" target="_blank">{E(c["label"] or host(c["url"]))}</a>')
            elif c["label"] and c["label"] != c["email"]:
                t.append(E(c["label"]))
            if c["phone"]:
                t.append(E(c["phone"]))
            if c["email"]:
                t.append(f'<a href="mailto:{E(c["email"])}">{E(c["email"])}</a>')
            rows.append("<li>" + " · ".join(t) + "</li>")
        if o["whatsapp"]:
            h = wa_href(o["whatsapp"])
            txt = E(o["whatsapp"] if not o["whatsapp"].startswith("http") else "+" + re.sub(r"\D", "", o["whatsapp"]))
            rows.append(f'<li><span class="k">WhatsApp</span> ' + (f'<a href="{E(h)}" rel="noopener nofollow" target="_blank">{txt}</a>' if h else txt) + "</li>")
        if o["viber"]:
            rows.append(f'<li><span class="k">Viber</span> {E(viber_text(o["viber"]))}</li>')
        parts.append(f'<div class="line comp">{ICON["chat"]}<div><span class="k">Complaints and support</span><ul>{"".join(rows)}</ul></div></div>')
    soc = [(k, lab, o["social"][k]) for k, lab in SOCIAL if safe_href(o["social"].get(k, ""))]
    if soc:
        links = "".join(f'<a href="{E(u)}" rel="noopener nofollow" target="_blank">{lab}{ICON["ext"]}</a>' for k, lab, u in soc)
        parts.append(f'<p class="soc" aria-label="Social media">{links}</p>')
    if o["note"]:
        parts.append(f'<p class="note">{E(o["note"])}</p>')
    if o["status"] == "live":
        parts.append(f'<p class="src">Read on the office\'s own site, {nice_date(o["read_on"])}.</p>')
    # extra search words that are not in the card's own text (directory.js searches the card text plus these)
    blob = " ".join(x for x in [o["group"], o["province"], PROVINCE_NE.get(o["province"], ""), o["district"], CAT_WORDS.get(o["cat"], ""), o.get("keywords", "")] if x).lower()
    if o["name_ne"] == o["name_en"]:  # the office's site gives its name in English only
        names = f'<h4>{E(o["name_en"])}</h4>'
    else:
        names = f'<h4 lang="ne">{E(o["name_ne"])}</h4><p class="en">{E(o["name_en"])}{tr}</p>'
    compact = " compact" if o["status"] != "live" and not (o["phones"] or o["emails"]) else ""
    return (f'<article class="card s-{o["status"]}{compact}" id="o-{E(o["id"])}" data-cat="{o["cat"]}" data-prov="{E(o["province"])}" '
            f'data-status="{o["status"]}" data-k="{E(blob)}">'
            f'<header><span class="ico c-{o["cat"]}">{ICON[o["cat"]]}</span><div class="names">{names}</div></header>'
            f'<p class="pill p-{o["status"]}">{ICON[st_icon]}{st_label}</p>{"".join(parts)}</article>')


def group_blocks(cat, offices):
    """Split a category's offices into titled groups."""
    out = []
    if cat in ("province", "district", "local"):
        for p in PROVINCES:
            sub = [o for o in offices if o["province"] == p]
            if not sub:
                continue
            if cat in ("province", "local"):
                order = GROUP_ORDER[cat]
                sub.sort(key=lambda o: order.index(o["group"]))  # a stable sort: offices keep their district order inside each kind
            title = f'{p} Province <span lang="ne">{PROVINCE_NE[p]} प्रदेश</span>'
            out.append((title, sub))
        rest = [o for o in offices if o["province"] not in PROVINCES]
        if rest:
            out.append(("District not stated on the official list", rest))
    else:
        order = GROUP_ORDER.get(cat) or list(dict.fromkeys(o["group"] for o in offices))  # no fixed order: groups as they first appear
        for g in order:
            sub = [o for o in offices if o["group"] == g]
            if sub:
                out.append((E(GROUP_PLURAL.get(g, g)), sub))
    return out


def quick_lines(offices):
    """Short hotlines shown at the top: only numbers the offices' own sites show, 3 or 4 digits long."""
    out, seen = [], set()
    want = [("hello-sarkar", None), ("police", "प्रहरी कन्ट्रोल"), ("ciaa", None), ("ecn", None), ("ndrrma", None), ("moha", None),
            ("ssf", None), ("erc", None), ("kathmandu", None)]
    by = {o["id"]: o for o in offices}
    for oid, lab in want:
        o = by.get(oid)
        if not o:
            continue
        for p in o["toll_free"] + o["phones"]:
            t = p.get("tel", "")
            if t and len(t) <= 4 and t not in seen and (lab is None or p["label"] == lab):
                seen.add(t)
                out.append((o, p))
                break
    return out


def phone_rows(offices):
    rows = []
    for o in offices:
        def add(line, p, kind):
            rows.append(f'<tr data-cat="{o["cat"]}" data-prov="{E(o["province"])}" data-status="{o["status"]}">'
                        f'<th scope="row"><a href="#o-{E(o["id"])}" lang="ne">{E(o["name_ne"])}</a><span>{E(o["name_en"])}</span></th>'
                        f'<td>{E(line)}</td><td class="num">{tel(p)}</td><td><span class="kind k-{kind}">{kind}</span></td></tr>')
        for p in o["toll_free"]:
            add(p["label"] or "Hotline", p, "hotline")
        for p in o["phones"]:
            add(p["label"] or "Office", p, "office")
        for p in o["people"]:
            if p["phone"]:
                add((p["role_as_written"] + ": " + p["name"]).strip(": "), {"number": p["phone"], "tel": p["tel"]}, "officer")
    return rows


def poll_section():
    """The poll block. Votes live on GitHub issues (a thumbs-up each); the page never invents a count."""
    path = os.path.join(ROOT, "data", "poll.json")
    if not os.path.exists(path):
        return "", ""
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    if not all(o.get("issue") for o in p["options"]):
        return "", ""  # no real place to vote yet: show no poll at all
    tiles = []
    for o in p["options"]:
        url = f'https://github.com/{p["repo"]}/issues/{int(o["issue"])}'
        tiles.append(f'<li class="popt" data-issue="{int(o["issue"])}"><span class="ico c-poll">{ICON[o["icon"]]}</span>'
                     f'<div class="pinfo"><b>{E(o["label"])}</b><span lang="ne">{E(o["label_ne"])}</span>'
                     f'<div class="pbar" aria-hidden="true"><i></i></div></div>'
                     f'<span class="pcount" aria-live="polite"></span>'
                     f'<a class="pvote" href="{E(url)}" rel="noopener" target="_blank">{ICON["thumb"]}Vote<span class="sr"> for {E(o["label"])} on GitHub</span></a></li>')
    sec = (f'<section class="poll" id="poll" data-repo="{E(p["repo"])}" data-label="{E(p["label"])}"><div class="wrap">'
           f'<p class="eyebrow dark">Poll <span lang="ne">मतदान</span></p>'
           f'<h2>{E(p["question"])}</h2><p class="poll-ne" lang="ne">{E(p["question_ne"])}</p>'
           f'<ul class="popts">{"".join(tiles)}</ul>'
           f'<p class="phow">{ICON["info"]}<span>To vote, open your choice and give it a thumbs-up on GitHub. You need a GitHub account. Please pick one. '
           f'<span id="pstate">Open an option to see its votes.</span></span></p>'
           f'</div></section>')
    teaser = f'<a class="poll-link" href="#poll">{ICON["thumb"]}<span>Poll: {E(p["question"])}</span></a>'
    return sec, teaser


def main():
    POLL, POLL_TEASER = poll_section()
    POLL_JS = '<script src="poll.js" defer></script>' if POLL else ""
    with open(os.path.join(ROOT, "data", "directory.json"), encoding="utf-8") as f:
        data = json.load(f)
    meta, offices = data["meta"], data["offices"]
    read_on = nice_date(meta["read_on"])
    n_live = sum(1 for o in offices if o["status"] == "live")
    n_listed = sum(1 for o in offices if o["status"] == "listed")
    n_unc = sum(1 for o in offices if o["status"] == "unconfirmed")
    prows = phone_rows(offices)
    n_local = sum(1 for o in offices if o["cat"] == "local")
    n_local_nosite = sum(1 for o in offices if o["cat"] == "local" and not o["website"])
    n_off_listed = sum(1 for o in offices if o["cat"] == "office" and o["status"] != "live")
    n_area_closed = sum(1 for o in offices if o["cat"] == "district" and o["group"] != "District Coordination Committee" and o["status"] != "live")
    _dcc = {o["district"]: o for o in offices if o["group"] == "District Coordination Committee"}
    _closed = sorted(d for d, o in _dcc.items() if o["status"] != "live")
    dcc_closed = ", ".join(_closed[:-1]) + (" and " if len(_closed) > 1 else "") + _closed[-1] if _closed else "none"
    n_dcc_none = len({o["district"] for o in offices if o["group"] == "District Administration Office"} - set(_dcc))
    unc_names = "; ".join(E(o["name_en"]) for o in offices if o["status"] == "unconfirmed")
    n_local_contact = sum(1 for o in offices if o["cat"] == "local" and (o["phones"] or o["emails"]))
    n_pmin = sum(1 for o in offices if o["group"] == "Provincial ministry" and o["status"] != "live")

    chips = [f'<button type="button" class="chip on" data-cat="all" aria-pressed="true">All <span class="n">{len(offices)}</span></button>']
    sections = []
    for key, short, ne, title, desc in CATS:
        sub = [o for o in offices if o["cat"] == key]
        chips.append(f'<button type="button" class="chip" data-cat="{key}" aria-pressed="false">{ICON[key]}{short} <span lang="ne">{ne}</span> '
                     f'<span class="n">{len(sub)}</span></button>')
        live = sum(1 for o in sub if o["status"] == "live")
        blocks = "".join(f'<div class="group"><h3>{t} <span class="gn">{len(s)}</span></h3><div class="grid">{"".join(card(o, meta["read_on"]) for o in s)}</div></div>'
                         for t, s in group_blocks(key, sub))
        sections.append(f'<section class="cat" id="{key}" data-cat="{key}"><div class="cat-head"><span class="ico big c-{key}">{ICON[key]}</span>'
                        f'<div><h2>{E(title)} <span lang="ne">{ne}</span></h2><p>{E(desc)} <b>{len(sub)}</b> listed, <b>{live}</b> read live.</p></div></div>{blocks}</section>')

    quick = "".join(
        f'<li><a href="tel:{E(p["tel"])}"><b>{E(p["number"].translate(DEV))}</b><span lang="ne">{E(o["name_ne"])}</span>'
        f'<i>{E(o["name_en"].split(" (")[0])}</i></a></li>' for o, p in quick_lines(offices))
    hs = next(o for o in offices if o["id"] == "hello-sarkar")
    hs_extra = ""
    if hs["whatsapp"]:
        hs_extra = (f'<p class="hs">Hello Sarkar also takes complaints on WhatsApp and Viber at '
                    f'<a href="{E(wa_href(hs["whatsapp"]))}" rel="noopener nofollow" target="_blank">{E(viber_text(hs["viber"]))}</a>, as its portal shows.</p>')
    prov_opts = "".join(f'<option value="{p}">{p} · {PROVINCE_NE[p]}</option>' for p in PROVINCES)
    desc = (f"An open directory of Nepal government offices: websites, phone numbers, spokespersons, information officers, complaint channels "
            f"and social media, copied from each office's own site. Checked {read_on}.")

    page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
{SEARCH_META}<meta name="description" content="{E(desc)}">
<meta property="og:site_name" content="GovTech Nepal"><meta property="og:title" content="Nepal Government Directory"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="website">
<meta name="theme-color" content="#0B1530">
<link rel="icon" href="assets/mark.svg" type="image/svg+xml">
<link rel="preload" href="assets/fonts/Mukta-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="directory.css">
<script>try{{var t=localStorage.getItem('gtn-theme');if(t)document.documentElement.setAttribute('data-theme',t)}}catch(e){{}}</script>
</head>
<body>
{SPRITE if not INLINE_ICONS else ""}
<a class="skip" href="#find">Skip to the directory</a>
<header class="top"><div class="wrap bar">
  <a class="brand" href="{SITE}/" aria-label="GovTech Nepal, home">{MARK}<span class="wm"><span class="wm-en">GovTech <span>Nepal</span></span><span class="wm-ne" lang="ne">गभटेक नेपाल</span></span></a>
  <div class="tools"><a class="lnk" href="#about">How it was made</a><a class="lnk" href="#data">Data</a>
  <button class="theme-btn" type="button" aria-pressed="false" aria-label="Dark mode" title="Toggle dark mode">{ICON["moon"]}</button></div>
</div></header>

<main>
<section class="hero"><div class="wrap hero-in">
  <div class="hero-text">
    <p class="eyebrow">Open directory <span lang="ne">खुला निर्देशिका</span></p>
    <h1>Nepal Government Directory</h1>
    <p class="h1-ne" lang="ne">नेपाल सरकारका कार्यालय, सम्पर्क व्यक्ति र टेलिफोन निर्देशिका</p>
    <p class="lead">Websites, phone numbers, spokespersons, information officers, complaint channels and social media of government offices, copied from each office's own site.</p>
    <p class="checked">{ICON["check"]}Checked on {read_on}. Officers change often, so confirm on the office's site before you rely on a name.</p>
    {POLL_TEASER}
  </div>
  <div class="hero-art" aria-hidden="true">
    <svg viewBox="0 0 360 250" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <g stroke="#9DB8FF" stroke-width="1.2" opacity=".35"><path d="M10 214h340"/><path d="M40 226h280"/></g>
      <g stroke="#F7F5F0" stroke-width="2.6"><path d="M64 98 180 44l116 54"/><path d="M76 98h208"/><path d="M84 112v84M116 112v84M148 112v84M212 112v84M244 112v84M276 112v84"/>
      <path d="M70 198h220M58 212h244"/><path d="M168 198v-52a12 12 0 0 1 24 0v52"/><path d="M180 44V16"/></g>
      <path d="M180 16l26 9-26 9" fill="#DC143C" stroke="#DC143C" stroke-width="2"/><path d="M180 30l20 8-20 8" fill="#DC143C" stroke="#DC143C" stroke-width="2"/>
      <g transform="translate(262 20)"><rect width="78" height="56" rx="12" fill="#F7F5F0"/><path d="M18 56l-4 16 20-16" fill="#F7F5F0"/>
      <path d="M26 20h6l3 8-4 3a22 22 0 0 0 12 12l3-4 8 3v6a4 4 0 0 1-4 4A31 31 0 0 1 22 24a4 4 0 0 1 4-4z" stroke="#003893" stroke-width="2.6"/></g>
      <g transform="translate(18 34)"><rect width="74" height="50" rx="12" fill="#DC143C"/><path d="M14 16l23 16 23-16" stroke="#F7F5F0" stroke-width="2.6"/><rect x="12" y="12" width="50" height="28" rx="4" stroke="#F7F5F0" stroke-width="2.6"/></g>
    </svg>
  </div>
</div>
<div class="wrap"><ul class="stats">
  <li><b>{len(offices)}</b><span>offices listed</span></li>
  <li><b>{n_live}</b><span>read live on their own site</span></li>
  <li><b>{meta["people"]}</b><span>named focal persons</span></li>
  <li><b>{len(prows)}</b><span>phone lines</span></li>
</ul></div></section>

<section class="quick"><div class="wrap">
  <h2 class="qh">{ICON["phone"]}Short numbers to remember <span lang="ne">छिटो सम्पर्क</span></h2>
  <ul class="ql">{quick}</ul>{hs_extra}
</div></section>

<section class="find" id="find"><div class="wrap">
  <div class="search">{ICON["search"]}<label class="sr" for="q">Search offices, people or numbers</label>
    <input id="q" type="search" placeholder="Search an office, a person or a number. Try अर्थ, Lok Sewa or 1111" autocomplete="off" spellcheck="false"></div>
  <div class="chips" role="group" aria-label="Level of government">{"".join(chips)}</div>
  <div class="opts">
    <label class="sel"><span>Province</span><select id="prov"><option value="">All provinces</option>{prov_opts}</select></label>
    <label class="chk"><input type="checkbox" id="live"> Only offices read live</label>
    <div class="view" role="group" aria-label="View"><button type="button" class="vbtn on" data-view="cards" aria-pressed="true">Offices</button><button type="button" class="vbtn" data-view="phones" aria-pressed="false">Phone list</button></div>
  </div>
  <p class="count" id="count" aria-live="polite">{len(offices)} offices</p>
</div></section>

<div class="wrap legend"><span class="pill p-live">{ICON["check"]}Read live</span><span>contacts copied from the office's own site on {read_on} ({n_live})</span>
<span class="pill p-listed">{ICON["list"]}From official list</span><span>address, and sometimes phone and email, as an official page gives them; own site not read yet ({n_listed})</span>
<span class="pill p-unconfirmed">{ICON["alert"]}Not confirmed</span><span>site did not open, so no contact is shown ({n_unc})</span></div>

<div class="wrap" id="cards">{"".join(sections)}</div>

<section class="wrap phones-view" id="phones">
  <h2>Phone list <span lang="ne">टेलिफोन निर्देशिका</span></h2>
  <p class="muted">Every number on this page in one table, {len(prows)} lines. Numbers are written as each office writes them.</p>
  <div class="tblwrap"><table><thead><tr><th scope="col">Office</th><th scope="col">Line</th><th scope="col">Number</th><th scope="col">Type</th></tr></thead>
  <tbody>{"".join(prows)}</tbody></table></div>
</section>
<p class="wrap empty" id="empty" hidden>Nothing matches. Try a shorter word, or clear the filters.</p>

{POLL}

<section class="about" id="about"><div class="wrap cols">
  <div><h2>How this directory was made</h2>
  <p>Each contact here was copied from the office's own website, opened live on {read_on}. Nothing was filled in from memory or from unofficial directories. Where an office's site did not open, the office is still listed, marked <b>Not confirmed</b>, and shows no contact.</p>
  <p>Names in Nepali are as the office writes them. An English name with a star is our own translation, because the office's site shows none.</p>
  <p>Ministry names follow the national portal, nepal.gov.np, as read on {read_on}. District offices follow the Ministry of Home Affairs list, and each was read on its own staff page. Entries marked <b>From official list</b> come from an official page named on the card: a district office, a province or a ministry.</p></div>
  <div><h2>What is not in yet</h2>
  <ul class="todo"><li>Contacts of the {n_unc} offices whose sites did not open: {unc_names}.</li>
  <li>Websites and contacts of {n_local_nosite} local levels in Kapilvastu, Arghakhanchi and Bajhang. Their district coordination committee lists did not open, so they are listed by name from the district office's page. All 753 local levels are listed, {n_local_contact} with a phone or email.</li>
  <li>Contacts of {n_off_listed} departments, offices and missions abroad whose own sites were not read or did not open. They are listed with their websites.</li>
  <li>Bodies that a ministry names on its list without a website, such as land revenue offices and child correction homes, and the offices under the ministries whose sites show no list of their bodies.</li>
  <li>Karnali's province portal did not open, so the seven Karnali ministries found by search may not be the full set.</li>
  <li>Contacts of {n_area_closed} area administration offices whose own sites did not open. The district coordination committees of Sunsari, Kapilvastu, Arghakhanchi, Rukum West and Bajhang, whose sites answer with an error.</li></ul>
  <p class="disc">GovTech Nepal is an independent community project. This is not a Government of Nepal website. Found a mistake or a change? Tell us on <a href="{GITHUB}" rel="noopener" target="_blank">GovTech Nepal's GitHub</a>.</p></div>
</div></section>

<section class="data" id="data"><div class="wrap">
  <h2>Open data</h2>
  <p class="muted">The page is built from one file. Take it, check it, improve it.</p>
  <p class="dl"><a href="data/directory.json">{ICON["download"]}directory.json</a><a href="data/offices.csv">{ICON["download"]}offices.csv</a><a href="data/people.csv">{ICON["download"]}people.csv</a><a href="data/phones.csv">{ICON["download"]}phones.csv</a></p>
</div></section>
</main>

<footer class="foot"><div class="wrap fbar">
  <a class="brand sm" href="{SITE}/">{MARK}<span class="wm"><span class="wm-en">GovTech <span>Nepal</span></span></span></a>
  <p>GovTech Nepal · Gati <span class="sep">|</span> Niraj Bhusal</p>
  <p class="muted">Checked {read_on}. Open-source technology for public service.</p>
</div></footer>
<script src="directory.js" defer></script>{POLL_JS}
</body>
</html>
'''
    out = os.path.join(ROOT, "preview.html" if INLINE_ICONS else ("artifact.html" if ARTIFACT else "index.html"))
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote", out, len(page), "bytes;", len(offices), "offices;", len(prows), "phone rows")


if __name__ == "__main__":
    main()
