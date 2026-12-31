# Nepal Government Directory

An open directory of Nepal government offices by GovTech Nepal: websites, phone numbers, spokespersons, information officers, complaint channels, WhatsApp or Viber lines and social media, for federal bodies, commissions, authorities, provinces, districts and local levels.

GovTech Nepal is an independent community project. This is not a Government of Nepal website.

## What is in it (checked 28 and 29 Dec 2026)

| Level | Listed | Read live | From an official list | Not confirmed |
|---|---|---|---|---|
| Federal government | 25 | 25 | 0 | 0 |
| Departments, offices and missions abroad | 172 | 138 | 34 | 0 |
| Commissions and constitutional bodies | 18 | 17 | 0 | 1 |
| Authorities, regulators and services | 23 | 23 | 0 | 0 |
| Provincial governments | 80 | 76 | 1 | 3 |
| District and area administration offices, coordination committees | 236 | 226 | 10 | 0 |
| Offices of ministries and departments in the districts | 2010 | 524 | 1486 | 0 |
| Local governments | 753 | 461 | 292 | 0 |
| **Total** | **3317** | **1490** | **1823** | **4** |

- **Read live**: the office's own site opened on the read date and the contacts were copied from it.
- **From an official list**: all of the card, or the part its note names (the office's own site leaves it out). The address, and for many local levels a phone and email, come from an official page that opened: the province portal for provincial ministries, a district office's or district coordination committee's site for that district's offices and local levels, the Bagmati and Koshi lists of local levels, and a ministry's own list or links for departments.
- **Not confirmed**: the site did not open. The address comes from a web search and no contact is shown.

## The rule

Every contact is copied as written from the office's own website, or from the official list its card names. Nothing is filled in from memory or from unofficial directories. If it could not be read, it is left empty and marked.

Ministry names follow the national portal, nepal.gov.np, as read on 28 Dec 2026. Names in Nepali are as each office writes them. An English name is the site's own where it shows one; otherwise it is an unofficial translation (`name_en_source: "translation"`, a star on the page).

## Files

- `index.html`, `district-offices.html`: the old page addresses, which lead on to govtechnepal.com, where the directory is read now (`scripts/forward.py`, `data/forward.json`).
- `directory.css`, `directory.js`: for the full pages that `scripts/build.py` still writes to check the data. Every office is written into the HTML, so it reads without JavaScript; the script adds search, filters and the phone list view.
- `data/directory.json`: the source of truth the page is built from.
- `data/offices.csv`, `data/people.csv`, `data/phones.csv`: the same data as tables. `phones.csv` is the telephone directory.
- `data/cards.json`, `data/cards.csv`: one card per office, every card with the same fields in the same order (see "One card for every office" below).
- `data/districts.json`: for each of the 77 districts, its province, its district office, its coordination committee, its area and border administration offices and its local levels by kind. Use it for filters by district.
- `data/changes.json`: offices that merged, moved to a new address, were renamed, changed an officer, or whose own site shows another phone or email than the official list, each with the page that shows it.
- `data/research/*.json`, `data/research/dao/*.jsonl`, `data/research/prov/*.jsonl`: what was read from each site, with the exact text each value came from. `spotcheck.json` is a second, independent read of 12 offices; all 12 matched.
- `scripts/merge.py`: builds `data/` from `data/research/`.
- `scripts/build.py`: builds `index.html` from `data/directory.json`.
- `scripts/METHOD.md`: how each office was read.

```
python3 scripts/merge.py
python3 scripts/build.py
python3 -m http.server 8000   # then open http://localhost:8000
```

## Recheck office contacts

From the repository root, give the script one or more office IDs from `directory/data/directory.json`. The first command makes live requests. The tests run offline.

```
python3 directory/scripts/verify_contacts.py daolamjung ird
python3 -m unittest discover -s directory/scripts -p test_verify_contacts.py
```

The script reads only the selected offices' recorded HTTPS sources on their own `.gov.np` host. It checks office phones, toll-free lines and emails on entries marked `live`. It skips individual staff details. Requests are sequential, at least two seconds apart per host, with certificate checks, a 10-second socket timeout, a 2 MiB page limit and no redirects or retries.

Each output line is a JSON object. The `fields` keys use zero-based positions in the office record. A matching field points to the page where the value appeared.

- `matched` means all office contacts checked appeared in the HTML text. A match alone cannot establish who answers the number or whether the information is current.
- `review` means a value was absent, needs manual review (such as a short code), or the card is partly based on a list. If the note does not identify which fields came from a list, the script skips the partial card.
- `inconclusive` means a source was unavailable or unsuitable and at least one comparable value is still unconfirmed.
- `skipped` means the office has no eligible source or comparable contact, or has yet to be read directly.

Open the source before suggesting a correction. A site may split a number across elements or load contacts with JavaScript. The script leaves the directory and its verification dates unchanged.

## One card for every office

`data/cards.json` gives each of the offices the same card. A field with nothing confirmed is an empty string, never a guess.

| Field | What it holds |
|---|---|
| `name`, `name_en`, `kind` | the office's name in Nepali and English, and what kind of office it is |
| `location`, `location_from` | the address as the office writes it (`site`), or the district and province from the official list (`list`) |
| `district`, `province` | for filters |
| `phone`, `toll_free`, `fax`, `whatsapp`, `email`, `website` | the office's own lines, as written, up to three each; the full lists stay in `directory.json` |
| `office_head`, `spokesperson`, `information_officer`, `grievance` | each with `name`, `title`, `phone`, `email`; `grievance` also has `url` for a complaint page |
| `status`, `source`, `read_on` | how the entry was confirmed, the page it came from and the date |
| `share_text` | the whole card as plain text, ready to copy or share in a message |

## Checked a second time (28 Dec 2026, afternoon)

- All 77 district administration offices were opened again and every stored phone, email and officer was compared with the staff page. 76 matched in full. Ramechhap had named a new information and complaints officer since the morning; the new name is shown.
- 59 of 64 official pages that list a district's local levels were opened again and all 588 stored rows matched (name, website, email, phone). Five did not open: Sunsari, Kapilvastu, Arghakhanchi, Rukum West and Bajhang.
- Added in the same pass: the own contact block of 72 district coordination committees (13 of them had no entry or no contact before), the staff pages of 80 area and border administration offices, and the fax line of the district offices that show one.
- The numbers of each check are in `meta.second_read` in `data/directory.json`; what was read is in `data/research/verify/` and `data/research/aao/`.

## Offices in the districts (since 29 Dec 2026)

- `district-offices.html` and the records whose `group` is named in `meta.groups` of `data/directory.json`: district-level offices of ministries and departments. The list comes from the parent body's own page (`data/research/units/lists/`), and each office's own site or page is read where it opens (`data/research/units/read/`). In so far, 2,010 offices in 32 groups: customs, inland revenue, treasury, land administration, survey, transport, courts, government attorneys, police, traffic police, prisons, immigration, post, election, health, hospitals, Ayurveda, electricity, telecom, roads, water, urban development, forests, national parks, agriculture, food quality, industry, statistics and the regional offices of national bodies.
- Not found on an official page: education units in the districts, transport offices of Sudurpashchim, division forest offices and health offices of Karnali, and several provinces' agriculture offices.

## Read on 29 Dec 2026

- 82 more departments, companies, embassies and consulates were read on their own sites, and 22 of the 28 local levels in Kapilvastu, Arghakhanchi and Bajhang that were known by name only. 23 of these records were then compared with the live pages a second time: no stored phone or email was wrong.
- Taken off the list: the embassy in South Africa and the consulate in San Francisco, which closed, and the Nepal Intermodal Transport Development Board, which was merged into Nepal Transit and Warehousing. `data/changes.json` gives the notice for each.
- No link is shown for two offices: one listed address now leads to an unrelated site, and one site carries a stranger's message.

## Not in yet

- Contacts of 4 offices whose sites did not open: Muslim Commission; Office of the Province Head, Karnali Province; Ministry of Industry, Tourism, Forest and Environment, Karnali Province; Ministry of Internal Affairs and Law, Karnali Province.
- Contacts of 7 local levels, whose official list gives none or whose own site shows a certificate warning. All 753 local levels are listed with a website, 746 with a phone or email.
- Contacts of 30 departments, offices and missions abroad whose own sites did not open or could not be read safely.
- Bodies that a ministry names without a website, such as child correction homes, and the offices under ministries whose sites show no list of their bodies.
- Karnali's province portal did not open, so the seven Karnali ministries found by search may not be the full set. Contacts of 2 provincial ministries are missing.
- Contacts of 6 area administration offices whose own sites did not open. The district coordination committees of 5 districts, whose sites answer with an error: Arghakhanchi, Bajhang, Kapilvastu, Rukum West, Sunsari.
- Own-site contacts of 121 local levels: their sites showed a certificate warning, did not open or showed only an old copy. On 171 more, the site opened but leaves out the phone or email, so that part comes from the official list.

## Corrections

Officers change often. If a name or number is out of date, open an issue or a pull request with the page on the office's own site that shows the current one.

Fonts: Mukta and Khand, SIL Open Font License (see `assets/fonts`).
