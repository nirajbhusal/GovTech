# Chitwan

Public data on Chitwan district, Nepal, with one folder for each of its seven local levels. Collected on 28 December 2026.

| Folder | Name | People | Ward offices | Schools | Colleges | Health facilities (hospitals) |
|---|---|---|---|---|---|---|
| bharatpur/ | भरतपुर महानगरपालिका | 4 | none yet | 215 of about 222 | 37 | 68 (30) |
| ichchhakamana/ | इच्छाकामना गाउँपालिका | 11 | 7 | 56 | 1 | 13 (1) |
| kalika/ | कालिका नगरपालिका | 5 | none yet | 46 | 1 | 11 (1) |
| khairahani/ | खैरहनी नगरपालिका | 67 | 13 | 48 | 4 | 15 (2) |
| madi/ | माडी नगरपालिका | none yet | none yet | 37 | 1 | 16 (1) |
| rapti/ | राप्ती नगरपालिका | none yet | none yet | 60 | 1 | 20 (1) |
| ratnanagar/ | रत्ननगर नगरपालिका | 20 | 16 | 52 | 6 | 19 (5) |

Ichchhakamana is a rural municipality (गाउँपालिका) and Bharatpur is a metropolitan city. The other five are municipalities.

## In each folder

- `office.csv`: address, phones, email, website, and population and area where found
- `people.csv`: leaders and staff, with post, phone and email
- `ward-offices.csv`: ward addresses and emails
- `schools.csv`: name, ward, place, highest class, and student numbers with the ministry's school code where the ministry list has them
- `colleges.csv`: name, university or board, and place
- `health-registry.csv`: every government facility in the national registry, and the private and community hospitals

Khairahani has its own lists from the municipality: `schools-and-colleges.csv` in place of the two files above, `health.csv`, `land-use.csv`, `other-offices.csv` and `details-with-sources.json`.

## The whole district

- `all-municipalities.csv`, `all-people.csv`, `all-ward-offices.csv`: every folder joined in one table
- `all-schools.csv`, `all-colleges.csv`: the same for the six municipalities other than Khairahani
- `all-health.csv`: the national registry for all seven
- `chitwan.json`: the same data as Chitwan, then each municipality, for use in code

The CSV files open in Excel or Google Sheets. An empty cell means the source does not give the value.

## Where the schools, colleges and health data come from

- Schools with an `iemis_code` are from the education ministry's list for school year 2079 (about 2022/23). Student numbers are for that year. `up_to_class` is the highest class band with students that year, and 0 means pre-school only.
- That list leaves out some schools. The missing ones (104) come from Edusanjal, an education website, and have no code or student numbers. Bharatpur is still about 7 short of the ministry total that Edusanjal quotes.
- `type` (public, private, religious or private nonprofit) comes from Edusanjal. It is empty where that site does not show it, which is most of Rapti.
- Technical institutes and training centres are left out, and so are two entries whose address is outside Chitwan.
- Population, households and area for Bharatpur, Ratnanagar, Rapti and Madi are 2021 census figures, read from DataNepal and Edusanjal, not from the census office directly. They leave out people living in institutions. The other three come from the local levels' own sites.
- Colleges come from Edusanjal. No official list was found.
- Health facilities come from the Ministry of Health's National Health Facility Registry, read on 28 December 2026. Private clinics, dental clinics, laboratories and NGOs in the registry are left out. In the names, HP means health post.

## Check before you rely on it

- Khairahani school names were typed from a page image and need a local proofread. Other names are spelled as the source spells them, mistakes included.
- `note` marks schools whose ward looks wrong in the source.
- The registry may list facilities that have closed or changed name.
- Rows marked "needs confirming" come from a search engine's copy of an official page.
- `post_en` and `what_the_post_does` are general explanations, not official job descriptions.
- Officers change at any time. The elected term ends around May 2027.
- Square kilometres in `land-use.csv` are calculated from the percentages.

Name the sources in the `source` columns if you publish this. The contacts are for public information, not for marketing or bulk messages.
