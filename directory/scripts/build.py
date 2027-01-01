#!/usr/bin/env python3
"""Build the static directory page from data/directory.json (Python 3, no dependencies).

    python3 scripts/build.py            -> writes index.html next to directory.css / directory.js

Every office card is written into the HTML itself, so the page reads without JavaScript;
directory.js only adds search, filters and the phone list switch.
"""
import html, json, os, re
from urllib.parse import urlencode, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = "https://govtechnepal.com"  # the project home page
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

# The Peak, the one GovTech Nepal logo (designs/govtech-nepal-logo-redesign/final-peak). Its two colours come from --logo-1 and
# --logo-2 in directory.css, so one drawing serves the light page, the dark page and the footer.
LOGO_PATHS = '<g transform="translate(4 7)"><g transform="scale(1.04167) translate(-2.000 -2.000)"><path fill="var(--logo-1)" d="M97.90 46.86L97.77 45.30L97.59 43.73L97.36 42.18L97.08 40.64L96.77 39.20L83.61 42.24L83.84 43.27L84.04 44.38L84.20 45.50L84.33 46.62L84.43 47.74L84.48 48.87L84.50 50.00L84.48 51.13L84.43 52.26L84.33 53.38L84.20 54.50L83.97 55.97L63.66 35.66L63.50 35.52L63.33 35.40L63.14 35.31L62.94 35.24L62.79 35.21L62.59 35.19L62.38 35.19L62.17 35.23L61.97 35.29L61.78 35.37L61.61 35.48L61.44 35.61L51.00 46.50L39.82 30.85L39.68 30.69L39.48 30.52L39.30 30.41L39.11 30.33L38.91 30.26L38.71 30.23L38.50 30.22L38.29 30.24L37.98 30.33L37.84 30.39L37.66 30.49L37.41 30.70L37.22 30.94L17.30 61.01L16.99 60.01L16.68 58.93L16.40 57.83L16.16 56.73L15.96 55.62L15.80 54.50L15.67 53.38L15.57 52.26L15.52 51.13L15.50 50.00L15.52 48.87L15.57 47.74L15.67 46.62L15.80 45.50L15.96 44.38L16.16 43.27L16.40 42.17L16.68 41.07L16.99 39.99L17.33 38.91L17.71 37.85L18.13 36.80L18.58 35.76L19.06 34.74L19.57 33.74L20.12 32.75L20.70 31.78L21.31 30.83L21.96 29.90L22.63 29.00L23.33 28.11L24.06 27.25L24.82 26.42L25.60 25.60L26.42 24.82L27.25 24.06L28.11 23.33L29.00 22.63L29.90 21.96L30.83 21.31L31.78 20.70L32.75 20.12L33.74 19.57L34.74 19.06L35.76 18.58L36.80 18.13L37.85 17.71L38.91 17.33L39.99 16.99L41.07 16.68L42.17 16.40L43.27 16.16L44.38 15.96L45.50 15.80L46.62 15.67L47.74 15.57L48.87 15.52L50.00 15.50L51.13 15.52L52.26 15.57L53.38 15.67L54.50 15.80L55.62 15.96L56.73 16.16L57.83 16.40L58.93 16.68L60.01 16.99L61.09 17.33L62.15 17.71L63.20 18.13L64.24 18.58L65.26 19.06L66.26 19.57L67.25 20.12L68.22 20.70L69.17 21.31L70.10 21.96L70.76 22.45L78.88 11.67L77.96 10.98L76.67 10.09L75.35 9.24L74.00 8.43L72.63 7.67L71.23 6.95L69.81 6.28L68.37 5.65L66.91 5.08L65.43 4.55L63.93 4.07L62.42 3.64L60.90 3.25L59.36 2.92L57.82 2.64L56.27 2.41L54.70 2.23L53.14 2.10L51.57 2.03L50.00 2.00L48.43 2.03L46.86 2.10L45.30 2.23L43.73 2.41L42.18 2.64L40.64 2.92L39.10 3.25L37.58 3.64L36.07 4.07L34.57 4.55L33.09 5.08L31.63 5.65L30.19 6.28L28.77 6.95L27.37 7.67L26.00 8.43L24.65 9.24L23.33 10.09L22.04 10.98L20.78 11.92L19.55 12.90L18.35 13.91L17.19 14.97L16.06 16.06L14.97 17.19L13.91 18.35L12.90 19.55L11.92 20.78L10.98 22.04L10.09 23.33L9.24 24.65L8.43 26.00L7.67 27.37L6.95 28.77L6.28 30.19L5.65 31.63L5.08 33.09L4.55 34.57L4.07 36.07L3.64 37.58L3.25 39.10L2.92 40.64L2.64 42.18L2.41 43.73L2.23 45.30L2.10 46.86L2.03 48.43L2.00 50.00L2.03 51.57L2.10 53.14L2.23 54.70L2.41 56.27L2.64 57.82L2.92 59.36L3.25 60.90L3.64 62.42L4.07 63.93L4.55 65.43L5.08 66.91L5.65 68.37L6.28 69.81L6.95 71.23L7.67 72.63L8.43 74.00L9.24 75.35L10.09 76.67L10.98 77.96L11.92 79.22L12.90 80.45L13.91 81.65L14.97 82.81L16.06 83.94L17.19 85.03L18.35 86.09L19.55 87.10L20.78 88.08L22.04 89.02L23.33 89.91L24.65 90.76L26.00 91.57L27.37 92.33L28.77 93.05L30.19 93.72L31.63 94.35L33.09 94.92L34.57 95.45L36.07 95.93L37.58 96.36L39.10 96.75L40.64 97.08L42.18 97.36L43.73 97.59L45.30 97.77L46.86 97.90L48.43 97.97L50.00 98.00L51.57 97.97L53.14 97.90L54.70 97.77L56.27 97.59L57.82 97.36L59.36 97.08L60.90 96.75L62.42 96.36L63.93 95.93L65.43 95.45L66.91 94.92L68.37 94.35L69.81 93.72L71.23 93.05L72.63 92.33L74.00 91.57L75.35 90.76L76.67 89.91L77.96 89.02L79.22 88.08L80.45 87.10L81.65 86.09L82.81 85.03L83.94 83.94L85.03 82.81L86.09 81.65L87.10 80.45L88.08 79.22L89.02 77.96L89.91 76.67L90.76 75.35L91.57 74.00L92.33 72.63L93.05 71.23L93.72 69.81L94.35 68.37L94.92 66.91L95.45 65.43L95.93 63.93L96.36 62.42L96.75 60.90L97.08 59.36L97.36 57.82L97.59 56.27L97.77 54.70L97.90 53.14L97.97 51.57L98.00 50.00L97.97 48.43Z"/><path fill="var(--logo-2)" d="M91.15 27.56L91.12 26.91L91.03 26.27L90.87 25.64L90.65 25.04L90.37 24.45L90.04 23.89L89.66 23.37L89.22 22.89L88.74 22.46L88.22 22.07L87.66 21.74L87.08 21.46L86.47 21.25L85.84 21.09L85.20 20.99L84.55 20.96L83.91 20.99L83.27 21.09L82.64 21.25L82.03 21.46L81.44 21.74L80.89 22.07L80.37 22.46L79.89 22.89L79.45 23.37L79.07 23.89L78.73 24.45L78.46 25.04L78.24 25.64L78.08 26.27L77.99 26.91L77.95 27.56L77.99 28.21L78.08 28.85L78.24 29.48L78.46 30.09L78.73 30.67L79.07 31.23L79.45 31.75L79.89 32.23L80.37 32.66L80.89 33.05L81.44 33.38L82.03 33.66L82.64 33.88L83.27 34.03L83.91 34.13L84.55 34.16L85.20 34.13L85.84 34.03L86.47 33.88L87.08 33.66L87.66 33.38L88.22 33.05L88.74 32.66L89.22 32.23L89.66 31.75L90.04 31.23L90.37 30.67L90.65 30.09L90.87 29.48L91.03 28.85L91.12 28.21Z"/></g><path fill="var(--logo-1)" transform="translate(126.00 68.62)" d="M21.20 0.60Q17.20 0.60 13.75 -0.85Q10.30 -2.30 7.70 -4.90Q5.10 -7.50 3.65 -11.00Q2.20 -14.50 2.20 -18.65Q2.20 -22.80 3.60 -26.33Q5.00 -29.85 7.55 -32.42Q10.10 -35.00 13.53 -36.42Q16.95 -37.85 21.00 -37.85Q25.05 -37.85 28.27 -36.50Q31.50 -35.15 33.75 -32.90Q36.00 -30.65 36.95 -27.90L30.10 -24.60Q29.15 -27.30 26.78 -29.08Q24.40 -30.85 21.00 -30.85Q17.70 -30.85 15.20 -29.30Q12.70 -27.75 11.33 -25.02Q9.95 -22.30 9.95 -18.65Q9.95 -15.00 11.40 -12.25Q12.85 -9.50 15.38 -7.95Q17.90 -6.40 21.20 -6.40Q23.75 -6.40 25.98 -7.38Q28.20 -8.35 29.58 -10.20Q30.95 -12.05 30.95 -14.65V-17.75L34.50 -14.75H21.00V-21.25H38.70V-17.30Q38.70 -12.75 37.20 -9.38Q35.70 -6.00 33.18 -3.77Q30.65 -1.55 27.53 -0.47Q24.40 0.60 21.20 0.60ZM55.25 0.60Q51.20 0.60 47.88 -1.25Q44.55 -3.10 42.58 -6.33Q40.60 -9.55 40.60 -13.65Q40.60 -17.80 42.58 -21.00Q44.55 -24.20 47.88 -26.05Q51.20 -27.90 55.25 -27.90Q59.30 -27.90 62.60 -26.05Q65.90 -24.20 67.88 -21.00Q69.85 -17.80 69.85 -13.65Q69.85 -9.55 67.88 -6.33Q65.90 -3.10 62.60 -1.25Q59.30 0.60 55.25 0.60ZM55.25 -6.15Q57.30 -6.15 58.83 -7.10Q60.35 -8.05 61.23 -9.75Q62.10 -11.45 62.10 -13.65Q62.10 -15.85 61.23 -17.53Q60.35 -19.20 58.83 -20.18Q57.30 -21.15 55.25 -21.15Q53.20 -21.15 51.65 -20.18Q50.10 -19.20 49.23 -17.53Q48.35 -15.85 48.35 -13.65Q48.35 -11.45 49.23 -9.75Q50.10 -8.05 51.65 -7.10Q53.20 -6.15 55.25 -6.15ZM81.05 0.00 70.30 -27.30H78.40L85.85 -6.65H82.75L90.20 -27.30H98.30L87.55 0.00ZM107.60 0.00V-30.50H98.15V-37.25H124.65V-30.50H115.35V0.00ZM136.35 0.60Q132.00 0.60 128.80 -1.32Q125.60 -3.25 123.85 -6.50Q122.10 -9.75 122.10 -13.70Q122.10 -17.80 123.92 -21.00Q125.75 -24.20 128.85 -26.05Q131.95 -27.90 135.85 -27.90Q139.10 -27.90 141.60 -26.88Q144.10 -25.85 145.82 -24.00Q147.55 -22.15 148.45 -19.73Q149.35 -17.30 149.35 -14.45Q149.35 -13.65 149.27 -12.88Q149.20 -12.10 149.00 -11.55H128.55V-17.05H144.75L141.20 -14.45Q141.70 -16.60 141.15 -18.28Q140.60 -19.95 139.22 -20.93Q137.85 -21.90 135.85 -21.90Q133.90 -21.90 132.50 -20.95Q131.10 -20.00 130.40 -18.15Q129.70 -16.30 129.85 -13.65Q129.65 -11.35 130.40 -9.60Q131.15 -7.85 132.70 -6.88Q134.25 -5.90 136.45 -5.90Q138.45 -5.90 139.88 -6.70Q141.30 -7.50 142.10 -8.90L148.10 -6.05Q147.30 -4.05 145.57 -2.55Q143.85 -1.05 141.50 -0.22Q139.15 0.60 136.35 0.60ZM165.90 0.60Q161.80 0.60 158.53 -1.28Q155.25 -3.15 153.32 -6.40Q151.40 -9.65 151.40 -13.70Q151.40 -17.75 153.30 -20.98Q155.20 -24.20 158.50 -26.05Q161.80 -27.90 165.90 -27.90Q168.95 -27.90 171.55 -26.85Q174.15 -25.80 176.00 -23.93Q177.85 -22.05 178.65 -19.50L172.15 -16.70Q171.45 -18.75 169.77 -19.95Q168.10 -21.15 165.90 -21.15Q163.95 -21.15 162.43 -20.20Q160.90 -19.25 160.03 -17.55Q159.15 -15.85 159.15 -13.65Q159.15 -11.45 160.03 -9.75Q160.90 -8.05 162.43 -7.10Q163.95 -6.15 165.90 -6.15Q168.15 -6.15 169.80 -7.35Q171.45 -8.55 172.15 -10.60L178.65 -7.75Q177.90 -5.35 176.05 -3.45Q174.20 -1.55 171.60 -0.47Q169.00 0.60 165.90 0.60ZM181.80 0.00V-37.85H189.30V-21.90L188.40 -23.10Q189.35 -25.55 191.48 -26.73Q193.60 -27.90 196.45 -27.90Q199.55 -27.90 201.88 -26.60Q204.20 -25.30 205.50 -22.98Q206.80 -20.65 206.80 -17.55V0.00H199.30V-15.95Q199.30 -17.55 198.68 -18.70Q198.05 -19.85 196.93 -20.50Q195.80 -21.15 194.30 -21.15Q192.85 -21.15 191.70 -20.50Q190.55 -19.85 189.93 -18.70Q189.30 -17.55 189.30 -15.95V0.00Z"/><path fill="var(--logo-2)" transform="translate(347.00 68.62)" d="M3.30 0.00V-37.25H9.25L29.25 -10.90L26.05 -10.15V-37.25H33.80V0.00H27.80L8.15 -26.55L11.05 -27.30V0.00ZM51.75 0.60Q47.40 0.60 44.20 -1.32Q41.00 -3.25 39.25 -6.50Q37.50 -9.75 37.50 -13.70Q37.50 -17.80 39.33 -21.00Q41.15 -24.20 44.25 -26.05Q47.35 -27.90 51.25 -27.90Q54.50 -27.90 57.00 -26.88Q59.50 -25.85 61.23 -24.00Q62.95 -22.15 63.85 -19.73Q64.75 -17.30 64.75 -14.45Q64.75 -13.65 64.67 -12.88Q64.60 -12.10 64.40 -11.55H43.95V-17.05H60.15L56.60 -14.45Q57.10 -16.60 56.55 -18.28Q56.00 -19.95 54.62 -20.93Q53.25 -21.90 51.25 -21.90Q49.30 -21.90 47.90 -20.95Q46.50 -20.00 45.80 -18.15Q45.10 -16.30 45.25 -13.65Q45.05 -11.35 45.80 -9.60Q46.55 -7.85 48.10 -6.88Q49.65 -5.90 51.85 -5.90Q53.85 -5.90 55.28 -6.70Q56.70 -7.50 57.50 -8.90L63.50 -6.05Q62.70 -4.05 60.98 -2.55Q59.25 -1.05 56.90 -0.22Q54.55 0.60 51.75 0.60ZM67.90 10.00V-27.30H74.90V-22.10L74.25 -23.60Q75.60 -25.65 77.93 -26.78Q80.25 -27.90 83.25 -27.90Q87.15 -27.90 90.30 -26.00Q93.45 -24.10 95.30 -20.88Q97.15 -17.65 97.15 -13.65Q97.15 -9.70 95.33 -6.45Q93.50 -3.20 90.35 -1.30Q87.20 0.60 83.20 0.60Q80.40 0.60 78.03 -0.43Q75.65 -1.45 74.20 -3.45L75.40 -5.00V10.00ZM82.30 -6.15Q84.40 -6.15 86.00 -7.10Q87.60 -8.05 88.50 -9.75Q89.40 -11.45 89.40 -13.65Q89.40 -15.85 88.50 -17.53Q87.60 -19.20 86.00 -20.18Q84.40 -21.15 82.30 -21.15Q80.30 -21.15 78.73 -20.20Q77.15 -19.25 76.28 -17.55Q75.40 -15.85 75.40 -13.65Q75.40 -11.45 76.28 -9.75Q77.15 -8.05 78.73 -7.10Q80.30 -6.15 82.30 -6.15ZM108.75 0.60Q105.80 0.60 103.65 -0.35Q101.50 -1.30 100.35 -3.08Q99.20 -4.85 99.20 -7.30Q99.20 -9.60 100.25 -11.38Q101.30 -13.15 103.48 -14.35Q105.65 -15.55 108.90 -16.05L117.25 -17.40V-11.90L110.25 -10.65Q108.65 -10.35 107.80 -9.62Q106.95 -8.90 106.95 -7.55Q106.95 -6.30 107.90 -5.60Q108.85 -4.90 110.25 -4.90Q112.10 -4.90 113.50 -5.70Q114.90 -6.50 115.68 -7.88Q116.45 -9.25 116.45 -10.90V-18.00Q116.45 -19.55 115.23 -20.60Q114.00 -21.65 111.90 -21.65Q109.90 -21.65 108.38 -20.55Q106.85 -19.45 106.15 -17.65L100.15 -20.50Q100.95 -22.80 102.70 -24.45Q104.45 -26.10 106.90 -27.00Q109.35 -27.90 112.25 -27.90Q115.70 -27.90 118.35 -26.65Q121.00 -25.40 122.48 -23.18Q123.95 -20.95 123.95 -18.00V0.00H116.95V-4.40L118.65 -4.70Q117.45 -2.90 116.00 -1.73Q114.55 -0.55 112.75 0.03Q110.95 0.60 108.75 0.60ZM128.20 0.00V-37.85H135.70V0.00Z"/></g>'
SPRITE = SPRITE.replace("</svg>", '<symbol id="gtn-logo" viewBox="0 0 493.45 114">' + LOGO_PATHS + "</symbol></svg>")
LOGO = '<svg class="logo" viewBox="0 0 493.45 114" width="173" height="40" aria-hidden="true"><use href="#gtn-logo"/></svg>'

CATS = [
    ("federal", "Federal", "संघ", "Federal government", "President, Prime Minister's Office, the 17 ministries, Parliament and the courts."),
    ("commission", "Commissions", "आयोग", "Commissions and constitutional bodies", "Lok Sewa, Election Commission, CIAA and the other constitutional and national commissions."),
    ("authority", "Authorities", "प्राधिकरण", "Authorities, regulators and services", "Nepal Rastra Bank, SEBON, other regulators, funds, and the departments people contact most."),
    ("office", "Departments", "विभाग", "Departments and offices", "Departments, offices, boards, companies and missions abroad. A group named Under a ministry comes from that ministry's own list of its bodies. A group named Linked by comes from links on a home page, which does not always mean the office works under that ministry."),
    ("province", "Provinces", "प्रदेश", "Provincial governments", "Chief Minister's Office, ministries, assembly and public service commission of each of the seven provinces."),
    ("district", "Districts", "जिल्ला", "District offices", "The 77 District Administration Offices, each read on its own site, with the coordination committees and area offices they link. Grouped by province. Offices of other ministries in the districts have a page of their own, linked at the top."),
    ("local", "Local", "स्थानीय तह", "Local governments", "All 753 metropolitan cities, municipalities and rural municipalities. More than 600 were read on their own sites. Where a site shows no phone or email, or did not open, the card carries what the official list of the district or province gives, and says so."),
]
CAT_WORDS = {"office": "department office विभाग कार्यालय", "federal": "federal संघ", "commission": "commission आयोग", "authority": "authority regulator प्राधिकरण", "province": "province provincial प्रदेश",
             "district": "district जिल्ला", "local": "local city municipality नगरपालिका स्थानीय"}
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
        "office_head": ("Head of office", "user")}
# Only a district administration office is headed by a Chief District Officer. The label is used where the post, as the
# office itself writes it, says exactly that; every other head is "Head of office", with the post as written beside it.
CDO = "Chief District Officer"
CDO_POST = re.compile(r"^\s*(प्रमुख जिल्ला अधिकारी|chief district officer)(?![\w\u0900-\u097f])", re.I)


def role_label(role, post):
    return CDO if role == "office_head" and CDO_POST.match(post or "") else ROLE[role][0]


def check_dial(page, offices):
    """Stops the build when a number to tap is not one whole number: it would ring somewhere else."""
    ok = re.compile(r"\+977([1-9]\d{7}|9[678]\d{8})|\+(?!977)\d{9,13}|0[1-9]\d{7}|9[678]\d{8}|1(66|80|81)0\d{7}|16180[1-9]\d{7}|\d{3,5}")
    bad = sorted({t for t in re.findall(r'href="tel:([^"]*)"', page) if not ok.fullmatch(t)})
    abroad = [(o["id"], p["tel"]) for o in offices if re.search("nepalembassy|nepalconsulate|nepalmission", o["id"])
              for p in o["phones"] + o["toll_free"] + o["people"] if p["tel"] and not p["tel"].startswith("+")]
    if bad or abroad:
        raise SystemExit(f"numbers to tap that are not whole: {bad[:8]} {abroad[:5]}")


def check_names(offices):
    """Stops the build when a local level has no English name of its own, only its kind and district."""
    bare = [o["id"] for o in offices if o["cat"] == "local" and (not o["name_en"] or re.search(r" in .* district$|\(city government\)", o["name_en"]))]
    seen = {}
    for o in offices:
        if o["cat"] == "local":
            seen.setdefault((o["name_en"].lower(), o["district"]), []).append(o["id"])
    twice = [v for v in seen.values() if len(v) > 1]
    if bare or twice:
        raise SystemExit(f"local levels without a name of their own: {bare[:8]} {twice[:5]}")


def check_heads(page, offices):
    """Stops the build when a card calls anyone a Chief District Officer whose own post does not say so."""
    tags = re.findall(r'<span class="tag t-(\w+)">([^<]*)</span>(?=(?:<span class="tag[^>]*>[^<]*</span>)*<span class="aw">([^<]*)</span>)', page)
    wrong = [t for t in tags if (t[1] == CDO) != (t[0] == "office_head" and bool(CDO_POST.match(html.unescape(t[2]))))]
    want = sum(1 for o in offices for p in o["people"] for r in p["roles"] if r == "office_head" and CDO_POST.match(p["role_as_written"]))
    not_dao = [o["id"] for o in offices if not o["id"].startswith("dao") and any(CDO_POST.match(p["role_as_written"]) for p in o["people"])]
    heads = sum(len(p["roles"]) for o in offices for p in o["people"])
    if wrong or not_dao or page.count(CDO + "</span>") != want or len(tags) != heads:
        raise SystemExit(f"office head labels are wrong: {wrong[:5]} {not_dao[:5]} {page.count(CDO + '</span>')} of {want}, {len(tags)} of {heads}")
SOCIAL = [("facebook", "Facebook"), ("x", "X"), ("youtube", "YouTube"), ("instagram", "Instagram"), ("tiktok", "TikTok"),
          ("linkedin", "LinkedIn"), ("telegram", "Telegram")]
def st(o):
    """What the card shows: "part" when the office's own site was read but some of the card comes from an official list."""
    return "part" if o["status"] == "live" and not o["matched"] and "list" in o["note"] else o["status"]


STATUS = {"live": ("Read live", "check"), "part": ("Partly from an official list", "list"), "listed": ("From official list", "list"), "unconfirmed": ("Not confirmed", "alert")}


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


def report_url(o):
    """Link to a pre-filled GitHub issue for a wrong phone number or contact."""
    title = "Wrong contact: " + (o.get("name_en") or o.get("name_ne") or o.get("id") or "")
    body = ("Office: " + (o.get("name_ne") or "") + " (" + (o.get("name_en") or "") + ")\n"
            "Website: " + (o.get("website") or "") + "\n"
            "What is wrong:\n"
            "What it should be (with the page where you saw it):\n")
    q = urlencode({"title": title, "body": body})
    return GITHUB + "/issues/new?" + q


def service_card(s):
    """A card for a common service, with where to go, steps and documents."""
    where = "".join(f'<a href="{E(x["href"])}">{E(x["label"])}</a>' for x in s.get("where", []))
    steps = "".join(f'<li>{E(x)}</li>' for x in s.get("steps", []))
    docs = "".join(f'<li>{E(x)}</li>' for x in s.get("documents", []))
    sources = "".join(f'<a href="{E(u)}" rel="noopener" target="_blank">{E(host(u))}{ICON["ext"]}</a> ' for u in s.get("sources", []))
    src_bits = []
    if s.get("more"):
        src_bits.append(f'<a href="{E(s["more"])}" rel="noopener" target="_blank"><span class="ui-en">Official site</span><span class="ui-ne" lang="ne">आधिकारिक साइट</span> {ICON["ext"]}</a>')
    if sources:
        src_bits.append(f'<span class="ui-en">Sources:</span><span class="ui-ne" lang="ne"> स्रोत:</span> {sources}')
    src_block = (f'<p class="src">{" ".join(src_bits)}</p>' if src_bits else "")
    blob = " ".join([s.get("title", ""), s.get("title_ne", ""), s.get("summary", ""), s.get("keywords", "")])
    return (f'<article class="card service" data-cat="service" data-k="{E(blob.lower())}">'
            f'<header><span class="ico c-authority">{ICON["info"]}</span><div class="names"><h4>{E(s["title"])}</h4>'
            f'<p class="en" lang="ne">{E(s["title_ne"])}</p></div></header>'
            f'<p class="why">{E(s["summary"])}</p>'
            f'<p class="line"><span class="k"><span class="ui-en">Where to go</span><span class="ui-ne" lang="ne">कहाँ जाने</span></span> {where}</p>'
            f'<p class="k"><span class="ui-en">Steps</span><span class="ui-ne" lang="ne">प्रक्रिया</span></p><ol class="steps">{steps}</ol>'
            f'<p class="k"><span class="ui-en">Commonly needed</span><span class="ui-ne" lang="ne">सामान्यतः चाहिने</span></p><ul class="docs">{docs}</ul>{src_block}</article>')


def card(o, read_on):
    st_label, st_icon = STATUS[st(o)]
    tr = "" if o["name_en_source"] in ("site", "list") or not o["name_en"] else '<abbr class="tr" title="Unofficial English translation. The office\'s site shows no English name.">*</abbr>'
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
        parts.append(f'<p class="line sub"><span class="k"><span class="ui-en">Fax</span><span class="ui-ne" lang="ne">फ्याक्स</span></span><span>{E(o["fax"])}</span></p>')
    if o["emails"]:
        parts.append(lines(o["emails"], lambda e: f'<li>{("<i>" + E(e["label"]) + "</i> ") if e["label"] else ""}<a href="mailto:{E(e["email"])}">{E(e["email"])}</a></li>', "mail", "email addresses"))
    if o["people"]:
        ps = []
        for p in o["people"]:
            role = next((r for r in p["roles"] if r != "other"), "other")
            label, icon = ROLE[role]
            tags = "".join(f'<span class="tag t-{r}">{E(role_label(r, p["role_as_written"]))}</span>' for r in p["roles"])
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
            rows.append(f'<li><span class="k"><span class="ui-en">WhatsApp</span><span class="ui-ne" lang="ne">व्हाट्सएप</span></span> ' + (f'<a href="{E(h)}" rel="noopener nofollow" target="_blank">{txt}</a>' if h else txt) + "</li>")
        if o["viber"]:
            rows.append(f'<li><span class="k"><span class="ui-en">Viber</span><span class="ui-ne" lang="ne">भाइबर</span></span> {E(viber_text(o["viber"]))}</li>')
        parts.append(f'<div class="line comp">{ICON["chat"]}<div><span class="k"><span class="ui-en">Complaints and support</span><span class="ui-ne" lang="ne">गुनासो र सहयोग</span></span><ul>{"".join(rows)}</ul></div></div>')
    soc = [(k, lab, o["social"][k]) for k, lab in SOCIAL if safe_href(o["social"].get(k, ""))]
    if soc:
        links = "".join(f'<a href="{E(u)}" rel="noopener nofollow" target="_blank">{lab}{ICON["ext"]}</a>' for k, lab, u in soc)
        parts.append(f'<p class="soc" aria-label="Social media">{links}</p>')
    if o["note"]:
        parts.append(f'<p class="note">{E(o["note"])}</p>')
    ru = report_url(o)
    if o["status"] == "live":
        parts.append(f'<p class="src"><span class="ui-en">Read on the office\'s own site, {nice_date(o["read_on"])}. </span><span class="ui-ne" lang="ne">{nice_date(o["read_on"])} मा कार्यालयकै साइटमा पढिएको। </span><a href="{E(ru)}" rel="noopener" target="_blank"><span class="ui-en">Report a wrong number</span><span class="ui-ne" lang="ne">गलत नम्बर रिपोर्ट गर्नुहोस्</span></a></p>')
    else:
        parts.append(f'<p class="src"><span class="ui-en">Checked {nice_date(o["read_on"])}. </span><span class="ui-ne" lang="ne">{nice_date(o["read_on"])} मा जाँचिएको। </span><a href="{E(ru)}" rel="noopener" target="_blank"><span class="ui-en">Report a wrong number</span><span class="ui-ne" lang="ne">गलत नम्बर रिपोर्ट गर्नुहोस्</span></a></p>')
    # extra search words that are not in the card's own text (directory.js searches the card text plus these)
    blob = " ".join(x for x in [o["group"], o["province"], PROVINCE_NE.get(o["province"], ""), o["district"], CAT_WORDS.get(o["cat"], ""), "dao cdo" if o["id"].startswith("dao") else "", o.get("keywords", "")] if x).lower()
    if o["name_ne"] == o["name_en"]:  # the office's site gives its name in English only
        names = f'<h4>{E(o["name_en"])}</h4>'
    else:
        names = f'<h4 lang="ne">{E(o["name_ne"])}</h4><p class="en">{E(o["name_en"])}{tr}</p>'
    compact = " compact" if o["status"] != "live" and not (o["phones"] or o["emails"]) else ""
    return (f'<article class="card s-{st(o)}{compact}" id="o-{E(o["id"])}" data-cat="{o["cat"]}" data-prov="{E(o["province"])}" '
            f'data-status="{st(o)}" data-k="{E(blob)}">'
            f'<header><span class="ico c-{o["cat"]}">{ICON[o["cat"]]}</span><div class="names">{names}</div></header>'
            f'<p class="pill p-{st(o)}">{ICON[st_icon]}{st_label}</p>{"".join(parts)}</article>')


def group_blocks(cat, offices):
    """Split a category's offices into titled groups."""
    out = []
    if cat in ("province", "district", "local") or cat not in CAT_WORDS:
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
            rows.append(f'<tr data-cat="{o["cat"]}" data-prov="{E(o["province"])}" data-status="{st(o)}">'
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


FORM_LINK = re.compile(r"https://(docs\.google\.com/forms/d/e/[A-Za-z0-9_-]+/viewform|forms\.gle/[A-Za-z0-9]+)")


def poll_section():
    """The poll block. Votes go into a Google Form; the page links to it and shows no count.
    Until data/poll.json has the form's link, no poll is shown at all."""
    path = os.path.join(ROOT, "data", "poll.json")
    if not os.path.exists(path):
        return "", ""
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    url = (p.get("form_url") or "").strip()
    if not url:
        return "", ""  # nowhere to vote yet
    if not FORM_LINK.fullmatch(url):
        raise SystemExit("poll.json: form_url must be the form's link for voters (docs.google.com/forms/d/e/.../viewform or forms.gle/...), "
                         "not its edit link: " + url)
    tiles = "".join(f'<li class="popt"><span class="ico c-poll">{ICON[o["icon"]]}</span>'
                    f'<div class="pinfo"><b>{E(o["label"])}</b><span lang="ne">{E(o["label_ne"])}</span></div></li>' for o in p["options"])
    # what the form asks of a voter is said only once it was checked on the form itself
    asks = {True: " You need to sign in to a Google account, so each account votes once.", False: " You don't need a Google account."}.get(p.get("sign_in"), "")
    sec = (f'<section class="poll" id="poll"><div class="wrap">'
           f'<p class="eyebrow dark">Poll <span lang="ne">मतदान</span></p>'
           f'<h2>{E(p["question"])}</h2><p class="poll-ne" lang="ne">{E(p["question_ne"])}</p>'
           f'<ul class="popts">{tiles}</ul>'
           f'<p class="pgo"><a class="pvote" href="{E(url)}" rel="noopener" target="_blank">{ICON["thumb"]}<span>Vote <span lang="ne">मत दिनुहोस्</span></span>{ICON["ext"]}</a></p>'
           f'<p class="phow">{ICON["info"]}<span>The vote opens in a Google Form. Pick one service there and send it.{asks}</span></p>'
           f'</div></section>')
    teaser = f'<a class="poll-link" href="#poll">{ICON["thumb"]}<span>Poll: {E(p["question"])}</span></a>'
    return sec, teaser


def main():
    render(False)
    if not (INLINE_ICONS or ARTIFACT):
        render(True)


def render(units):
    """units False: the directory. units True: district-offices.html, the ministries' and departments' offices in the districts."""
    global CATS
    POLL, POLL_TEASER = ("", "") if units else poll_section()  # the poll stands on the directory and the landing page only
    with open(os.path.join(ROOT, "data", "directory.json"), encoding="utf-8") as f:
        data = json.load(f)
    meta, everything = data["meta"], data["offices"]
    kinds = meta.get("groups", {})  # English name of each kind of district-level office: [English, Nepali]
    offices = [o for o in everything if (o["group"] in kinds) == units]
    n_units = len(everything) - len(offices) if not units else len(offices)
    n_all_live = sum(1 for o in everything if o["matched"])
    cats = CATS
    if units:
        cats = []
        slug = {k: re.sub(r"[^a-z]+", "-", k.lower()).strip("-") for k in kinds}
        offices = [dict(o, cat=slug[o["group"]]) for o in offices]
        for k, (en, ne) in kinds.items():
            if any(o["cat"] == slug[k] for o in offices):
                cats.append((slug[k], en, ne, GROUP_PLURAL.get(k, k + "s" if k.endswith("Office") or k.endswith("Court") else k), meta["group_notes"].get(k, "")))
                ICON[slug[k]] = ICON["district"]
    read_on = nice_date(meta["read_on"])
    if meta.get("read_from") and meta["read_from"] != meta["read_on"]:
        read_on = str(int(meta["read_from"][8:])) + " to " + read_on  # all days fall in December 2026
    n_en_list = sum(1 for o in offices if o["name_en_source"] == "list")
    n_live = sum(1 for o in offices if o["matched"])
    n_listed = sum(1 for o in offices if o["status"] == "listed" or (o["status"] == "live" and not o["matched"]))
    n_unc = sum(1 for o in offices if o["status"] == "unconfirmed")
    prows = phone_rows(offices)
    n_local = sum(1 for o in offices if o["cat"] == "local")
    n_local_nocontact = sum(1 for o in offices if o["cat"] == "local" and not o["phones"] and not o["emails"])
    n_off_listed = sum(1 for o in offices if o["cat"] == "office" and o["status"] != "live")
    n_area_closed = sum(1 for o in offices if o["cat"] == "district" and o["group"] in ("Area Administration Office", "Border Administration Office") and o["status"] != "live")
    _dcc = {o["district"]: o for o in offices if o["group"] == "District Coordination Committee"}
    _closed = sorted(d for d, o in _dcc.items() if o["status"] != "live")
    dcc_closed = ", ".join(_closed[:-1]) + (" and " if len(_closed) > 1 else "") + _closed[-1] if _closed else "none"
    n_dcc_none = len({o["district"] for o in offices if o["group"] == "District Administration Office"} - set(_dcc))
    unc_names = "; ".join(E(o["name_en"]) for o in offices if o["status"] == "unconfirmed")
    n_local_contact = sum(1 for o in offices if o["cat"] == "local" and (o["phones"] or o["emails"]))
    n_pmin = sum(1 for o in offices if o["group"] == "Provincial ministry" and o["status"] != "live")

    services_cards = ""
    services_section = ""
    if not units:
        spath = os.path.join(ROOT, "data", "services.json")
        if os.path.exists(spath):
            with open(spath, encoding="utf-8") as f:
                svc = json.load(f)
            services_cards = "".join(service_card(s) for s in svc.get("services", []))
            services_section = (f'<section class="wrap services-view" id="services">'
                                f'<h2><span class="ui-en">Services</span><span class="ui-ne" lang="ne">सेवा</span></h2>'
                                f'<p class="muted"><span class="ui-en">Common tasks people come to government offices for, with where to go, the usual steps and documents. '
                                f'Confirm the current requirement on the office\'s own site before you go.</span>'
                                f'<span class="ui-ne" lang="ne">सरकारी कार्यालय जाने सामान्य काम, कहाँ जाने, सामान्य प्रक्रिया र कागजातसहित। '
                                f'जानुअघि कार्यालयको साइटमा आजको आवश्यकता हेर्नुहोस्।</span></p>'
                                f'<div class="grid">{services_cards}</div>'
                                f'<p class="empty" id="empty-services" hidden><span class="ui-en">Nothing matches. Try a shorter word, or clear the filters.</span><span class="ui-ne" lang="ne">कुनै मिलेन। छोटो शब्द वा फिल्टर हटाएर हेर्नुहोस्।</span></p></section>')
    chips = [f'<button type="button" class="chip on" data-cat="all" aria-pressed="true">All <span class="n">{len(offices)}</span></button>']
    sections = []
    for key, short, ne, title, desc in cats:
        sub = [o for o in offices if o["cat"] == key]
        chips.append(f'<button type="button" class="chip" data-cat="{key}" aria-pressed="false">{ICON[key]}{short} <span lang="ne">{ne}</span> '
                     f'<span class="n">{len(sub)}</span></button>')
        live = sum(1 for o in sub if o["matched"])
        blocks = "".join(f'<div class="group"><h3>{t} <span class="gn">{len(s)}</span></h3><div class="grid">{"".join(card(o, meta["read_on"]) for o in s)}</div></div>'
                         for t, s in group_blocks(key, sub))
        sections.append(f'<section class="cat" id="{key}" data-cat="{key}"><div class="cat-head"><span class="ico big c-{key}">{ICON[key]}</span>'
                        f'<div><h2>{E(title)} <span lang="ne">{ne}</span></h2><p>{E(desc)} <b>{len(sub)}</b> listed, <b>{live}</b> read live.</p></div></div>{blocks}</section>')

    quick = "".join(
        f'<li><a href="tel:{E(p["tel"])}"><b>{E(p["number"].translate(DEV))}</b><span lang="ne">{E(o["name_ne"])}</span>'
        f'<i>{E(o["name_en"].split(" (")[0])}</i></a></li>' for o, p in quick_lines(offices))
    hs = next(o for o in everything if o["id"] == "hello-sarkar")
    hs_extra = ""
    if hs["whatsapp"]:
        hs_extra = (f'<p class="hs"><span class="ui-en">Hello Sarkar also takes complaints on WhatsApp and Viber at '
                    f'<a href="{E(wa_href(hs["whatsapp"]))}" rel="noopener nofollow" target="_blank">{E(viber_text(hs["viber"]))}</a>, as its portal shows.</span>'
                    f'<span class="ui-ne" lang="ne">हेलो सरकारले WhatsApp र Viber मा पनि गुनासो लिन्छ: '
                    f'<a href="{E(wa_href(hs["whatsapp"]))}" rel="noopener nofollow" target="_blank">{E(viber_text(hs["viber"]))}</a>।</span></p>')
    prov_opts = "".join(f'<option value="{p}">{p} · {PROVINCE_NE[p]}</option>' for p in PROVINCES)
    desc = (f"An open directory of Nepal government offices: websites, phone numbers, spokespersons, information officers, complaint channels "
            f"and social media, copied from the offices' own sites and official lists. Checked {read_on}.")

    page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{"Government offices in the districts of Nepal · GovTech Nepal" if units else TITLE}</title>
{SEARCH_META}<meta name="description" content="{E(desc)}">
<meta property="og:site_name" content="GovTech Nepal"><meta property="og:title" content="Nepal Government Directory"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="website">
<meta property="og:image" content="https://govtechnepal.com/directory/assets/share.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="GovTech Nepal: Government directory of Nepal"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0B1530">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self'; connect-src 'self' https://api.github.com; frame-ancestors 'none'; base-uri 'self'">
<link rel="icon" href="assets/mark.svg?v=p1" type="image/svg+xml">
<link rel="preload" href="assets/fonts/Mukta-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="directory.css?v=p1">
<script>try{{var t=localStorage.getItem('gtn-theme');if(t)document.documentElement.setAttribute('data-theme',t)}}catch(e){{}}</script>
<script>try{{var l=localStorage.getItem('gtn-lang');if(l)document.documentElement.setAttribute('data-lang',l)}}catch(e){{}}</script>
</head>
<body>
{SPRITE if not INLINE_ICONS else ""}
<a class="skip" href="#find"><span class="ui-en">Skip to the directory</span><span class="ui-ne">निर्देशिकामा जानुहोस्</span></a>
<header class="top"><div class="wrap bar">
  <a class="brand" href="{SITE}/" aria-label="GovTech Nepal, home">{LOGO}</a>
  <div class="tools"><nav class="nav-links"><a class="lnk" href="#about"><span class="ui-en">How it was made</span><span class="ui-ne">कसरी बनाइयो</span></a><a class="lnk" href="#data"><span class="ui-en">Data</span><span class="ui-ne">डेटा</span></a></nav>
  <button class="menu-btn" type="button" aria-expanded="false" aria-controls="nav-links" aria-label="Menu">&#9776;</button>
  <button class="lang-btn" type="button" aria-pressed="false" aria-label="Switch language" title="Switch language"><span class="ui-en">नेपाली</span><span class="ui-ne">English</span></button>
  <button class="theme-btn" type="button" aria-pressed="false" aria-label="Dark mode" title="Toggle dark mode">{ICON["moon"]}</button></div>
</div></header>

<main>
<section class="hero"><div class="wrap hero-in">
  <div class="hero-text">
    <p class="eyebrow">Open directory <span lang="ne">खुला निर्देशिका</span></p>
    <h1>{"Government offices in the districts" if units else "Nepal Government Directory"}</h1>
    <p class="h1-ne" lang="ne">{"जिल्लामा रहेका सरकारी कार्यालय, सम्पर्क र टेलिफोन" if units else "नेपाल सरकारका कार्यालय, सम्पर्क व्यक्ति र टेलिफोन निर्देशिका"}</p>
    <p class="lead"><span class="ui-en">Websites, phone numbers, spokespersons, information officers, complaint channels and social media of government offices, copied from the offices' own sites and from official lists.</span><span class="ui-ne" lang="ne">सरकारी कार्यालयका वेबसाइट, फोन नम्बर, प्रवक्ता, सूचना अधिकारी, गुनासो च्यानल र सामाजिक सञ्जाल, कार्यालयकै साइट र आधिकारिक सूचीबाट प्रतिलिपि गरिएको।</span></p>
    <p class="checked">{ICON["check"]}<span class="ui-en">Checked on {read_on}. Officers change often, so confirm on the office's site before you rely on a name.</span><span class="ui-ne" lang="ne">{read_on} मा जाँचिएको। अधिकारी बदलिन सक्छन्, त्यसैले नाममा भर नपर्नुहोस्।</span></p>
    <p class="jump"><a href="{"./" if units else "district-offices.html"}">{ICON["district"]}<span class="ui-en">{"All other offices: ministries, commissions, provinces and local governments" if units else f"{n_units} offices of ministries and departments in the districts"}</span><span class="ui-ne" lang="ne">{"अन्य सबै कार्यालय" if units else f"जिल्लामा रहेका {n_units} कार्यालय"}</span></a></p>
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
  <li><b>{len(offices) if units else len(everything)}</b><span><span class="ui-en">offices listed</span><span class="ui-ne" lang="ne">कार्यालय सूचीबद्ध</span></span></li>
  <li><b>{n_live if units else n_all_live}</b><span><span class="ui-en">read live on their own site</span><span class="ui-ne" lang="ne">आफ्नै साइटमा पढिएको</span></span></li>
  <li><b>{sum(1 for o in offices for x in o["people"] if x["name"]) if units else meta["people"]}</b><span><span class="ui-en">named focal persons</span><span class="ui-ne" lang="ne">नाम उल्लेख फोकल व्यक्ति</span></span></li>
  <li><b>{len(prows) if units else meta["numbers"]}</b><span><span class="ui-en">phone lines</span><span class="ui-ne" lang="ne">फोन लाइन</span></span></li>
</ul></div></section>

<section class="quick"{" hidden" if units else ""}><div class="wrap">
  <h2 class="qh">{ICON["phone"]}Short numbers to remember <span lang="ne">छिटो सम्पर्क</span></h2>
  <ul class="ql">{quick}</ul>{hs_extra}
</div></section>

<section class="find" id="find"><div class="wrap">
  <div class="search">{ICON["search"]}<label class="sr" for="q"><span class="ui-en">Search offices, people or numbers</span><span class="ui-ne" lang="ne">कार्यालय, व्यक्ति वा नम्बर खोज्नुहोस्</span></label>
    <input id="q" type="search" placeholder="Search an office, a person or a number. Try अर्थ, Lok Sewa or 1111" data-ph-en="Search an office, a person or a number. Try अर्थ, Lok Sewa or 1111" data-ph-ne="कार्यालय, व्यक्ति वा नम्बर खोज्नुहोस्। उदाहरण: अर्थ, Lok Sewa वा 1111" autocomplete="off" spellcheck="false"></div>
  <div class="chips" role="group" aria-label="Level of government">{"".join(chips)}</div>
  <div class="opts">
    <label class="sel"><span><span class="ui-en">Province</span><span class="ui-ne" lang="ne">प्रदेश</span></span><select id="prov"><option value="">All provinces · सबै प्रदेश</option>{prov_opts}</select></label>
    <label class="chk"><input type="checkbox" id="live"> <span class="ui-en">Only offices read live</span><span class="ui-ne" lang="ne">पढिएका कार्यालय मात्र</span></label>
    <div class="view" role="group" aria-label="View"><button type="button" class="vbtn on" data-view="cards" aria-pressed="true"><span class="ui-en">Offices</span><span class="ui-ne" lang="ne">कार्यालय</span></button>{('<button type="button" class="vbtn" data-view="services" aria-pressed="false"><span class="ui-en">Services</span><span class="ui-ne" lang="ne">सेवा</span></button>') if not units else ''}<button type="button" class="vbtn" data-view="phones" aria-pressed="false"><span class="ui-en">Phone list</span><span class="ui-ne" lang="ne">फोन सूची</span></button></div>
  </div>
  <p class="count" id="count" aria-live="polite">{len(offices)} offices</p>
</div></section>

<div class="wrap legend"><span class="pill p-live">{ICON["check"]}<span class="ui-en">Read live</span><span class="ui-ne" lang="ne">प्रत्यक्ष पढिएको</span></span><span>contacts copied from the office's own site on {read_on} ({n_live})</span>
<span class="pill p-listed">{ICON["list"]}<span class="ui-en">From official list</span><span class="ui-ne" lang="ne">आधिकारिक सूचीबाट</span></span><span>address, and sometimes phone and email, as an official page gives them; own site not read yet, or it leaves something out ({n_listed})</span>
<span class="pill p-unconfirmed">{ICON["alert"]}<span class="ui-en">Not confirmed</span><span class="ui-ne" lang="ne">पुष्टि नभएको</span></span><span>site did not open, so no contact is shown ({n_unc})</span></div>

<div class="wrap" id="cards">{"".join(sections)}
<p class="empty" id="empty" hidden><span class="ui-en">Nothing matches. Try a shorter word, or clear the filters.</span><span class="ui-ne" lang="ne">कुनै मिलेन। छोटो शब्द वा फिल्टर हटाएर हेर्नुहोस्।</span></p></div>

<section class="wrap phones-view" id="phones">
  <h2><span class="ui-en">Phone list</span><span class="ui-ne" lang="ne">टेलिफोन निर्देशिका</span></h2>
  <p class="muted"><span class="ui-en">Every number on this page in one table, {len(prows)} lines. Numbers are written as each office writes them.</span><span class="ui-ne" lang="ne">यस पृष्ठका सबै नम्बर एउटै तालिकामा, {len(prows)} लाइन। नम्बर कार्यालयले लेखेजस्तै छन्।</span></p>
  <p class="muted" style="font-size:.85rem"><span class="ui-en">On a narrow screen, scroll the table sideways to see every column.</span><span class="ui-ne" lang="ne">साँघुरो पर्दामा सबै स्तम्भ हेर्न तालिका तेर्सो सार्नुहोस्।</span></p>
  <div class="tblwrap"><table><thead><tr><th scope="col"><span class="ui-en">Office</span><span class="ui-ne" lang="ne">कार्यालय</span></th><th scope="col"><span class="ui-en">Line</span><span class="ui-ne" lang="ne">लाइन</span></th><th scope="col"><span class="ui-en">Number</span><span class="ui-ne" lang="ne">नम्बर</span></th><th scope="col"><span class="ui-en">Type</span><span class="ui-ne" lang="ne">प्रकार</span></th></tr></thead>
  <tbody>{"".join(prows)}</tbody></table></div>
</section>

{services_section}

{POLL}

<section class="about" id="about"><div class="wrap cols">
  <div><h2><span class="ui-en">How this directory was made</span><span class="ui-ne" lang="ne">यो निर्देशिका कसरी बनाइयो</span></h2>
  <p>Each contact was copied from the office's own website where it opened, and otherwise from the official list named on the card. Nothing was filled in from memory or from unofficial directories. Where an office's site did not open, the office is still listed, marked <b>Not confirmed</b>, and shows no contact.</p>
  <p>Names in Nepali are as the office writes them. An English name with a star is our own translation, because the office's site shows none. {n_en_list} local levels whose sites show none carry the English name from the federal affairs ministry's list of local levels.</p>
  <p>Offices of ministries and departments in the districts come from the parent body's own list, named on each card. Where the office has its own site or page and it opened, its contacts were read there, and the card says so.</p>
  <p>Ministry names follow the national portal, nepal.gov.np, as read on {read_on}. District offices follow the Ministry of Home Affairs list, and each was read on its own staff page. Entries marked <b>From official list</b> come from an official page named on the card: a district office, a province or a ministry.</p></div>
  <div><h2><span class="ui-en">What is not in yet</span><span class="ui-ne" lang="ne">अझै नआएका</span></h2>
  <ul class="todo"><li>Contacts of the {n_unc} offices whose sites did not open: {unc_names}.</li>
  <li>Contacts of {n_local_nocontact} local levels, whose official list gives none or whose own site shows a certificate warning. All 753 local levels are listed with a website, {n_local_contact} with a phone or email.</li>
  <li>Contacts of {n_off_listed} departments, offices and missions abroad whose own sites did not open or could not be read safely.</li>
  <li>Bodies that a ministry names on its list without a website, such as child correction homes, and the offices under the ministries whose sites show no list of their bodies.</li>
  <li>Karnali's province portal did not open, so the seven Karnali ministries found by search may not be the full set.</li>
  <li>Contacts of {n_area_closed} area administration offices whose own sites did not open. The district coordination committees of Sunsari, Kapilvastu, Arghakhanchi, Rukum West and Bajhang, whose sites answer with an error.</li></ul>
  <p class="disc">GovTech Nepal is an independent community project. This is not a Government of Nepal website. Found a mistake or a change? Tell us on <a href="{GITHUB}" rel="noopener" target="_blank">GovTech Nepal's GitHub</a>.</p></div>
</div></section>

<section class="data" id="data"><div class="wrap">
  <h2><span class="ui-en">Open data</span><span class="ui-ne" lang="ne">खुला डेटा</span></h2>
  <p class="muted"><span class="ui-en">The page is built from one file. Take it, check it, improve it.</span><span class="ui-ne" lang="ne">पृष्ठ एउटै फाइलबाट बनेको छ। लिनुहोस्, जाँच्नुहोस्, सुधार्नुहोस्।</span></p>
  <p class="dl"><a href="data/directory.json">{ICON["download"]}directory.json</a><a href="data/offices.csv">{ICON["download"]}offices.csv</a><a href="data/people.csv">{ICON["download"]}people.csv</a><a href="data/phones.csv">{ICON["download"]}phones.csv</a></p>
</div></section>
</main>

<footer class="foot"><div class="wrap fbar">
  <a class="brand sm" href="{SITE}/" aria-label="GovTech Nepal">{LOGO}</a>
  <p>GovTech Nepal <span class="sep">|</span> Niraj Bhusal</p>
  <p class="muted"><span class="ui-en">Checked {read_on}. Open-source technology for public service.</span><span class="ui-ne" lang="ne">{read_on} मा जाँचिएको। सार्वजनिक सेवाका लागि खुला प्रविधि।</span> <a href="https://github.com/nirajbhusal/GovTech/graphs/contributors" rel="noopener" target="_blank"><span class="ui-en">Contributors</span><span class="ui-ne" lang="ne">योगदानकर्ता</span></a></p>
</div></footer>
<script src="directory.js" defer></script>
</body>
</html>
'''
    out = os.path.join(ROOT, "preview.html" if INLINE_ICONS else ("artifact.html" if ARTIFACT else ("district-offices.html" if units else "index.html")))
    check_heads(page, offices)
    check_dial(page, offices)
    check_names(offices)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote", out, len(page), "bytes;", len(offices), "offices;", len(prows), "phone rows")


if __name__ == "__main__":
    main()
