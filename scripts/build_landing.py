#!/usr/bin/env python3
"""Build the landing page (index.html at the repository root) in the GovTech Nepal design.

    python3 directory/scripts/merge.py      # data
    python3 directory/scripts/build.py      # directory/index.html
    python3 scripts/build_landing.py        # index.html

It reuses the directory's styles, icons and poll block, so the two pages stay in step.
The poll appears here only when directory/data/poll.json has a real place to vote for every option.
"""
import html, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "directory", "scripts"))
import build as d  # noqa: E402  (the directory page builder)

E = lambda s: html.escape(s or "", quote=True)
SITE = "https://govtechnepal.github.io/ne/"  # the landing page address NB gave on 28 Dec 2026
GITHUB = "https://github.com/nirajbhusal/GovTech"


def main():
    with open(os.path.join(ROOT, "directory", "data", "directory.json"), encoding="utf-8") as f:
        data = json.load(f)
    meta, offices = data["meta"], data["offices"]
    read_on = d.nice_date(meta["read_on"])
    n_live = sum(1 for o in offices if o["matched"])
    n_lines = meta["numbers"]
    kinds = meta.get("groups", {})
    poll, _ = d.poll_section()
    poll = poll.replace('id="poll"', 'id="poll" data-landing="1"')
    levels = "".join(
        f'<a class="lv" href="directory/?level={key}"><span class="ico c-{key}">{d.ICON[key]}</span><span><b>{E(short)}</b>'
        f'<i lang="ne">{ne}</i></span><span class="n">{sum(1 for o in offices if o["cat"] == key and o["group"] not in kinds)}</span></a>'
        for key, short, ne, title, desc in d.CATS)
    n_units = sum(1 for o in offices if o["group"] in kinds)
    levels += (f'<a class="lv" href="directory/district-offices.html"><span class="ico c-district">{d.ICON["district"]}</span><span><b>In the districts</b>'
               f'<i lang="ne">जिल्लास्थित कार्यालय</i></span><span class="n">{n_units}</span></a>')
    desc = ("GovTech Nepal builds open-source technology for Nepal's public sector. Here: the Nepal Government Directory, "
            "with websites, phone numbers and focal persons of government offices.")
    nav_poll = '<a class="lnk" href="#poll">Poll</a>' if poll else ""
    page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GovTech Nepal · Open-source technology for public service</title>
<meta name="description" content="{E(desc)}">
<meta property="og:site_name" content="GovTech Nepal"><meta property="og:title" content="GovTech Nepal"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="website">
<meta property="og:image" content="https://nirajbhusal.github.io/GovTech/directory/assets/share.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="GovTech Nepal: Government directory of Nepal"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0B1530">
<link rel="icon" href="directory/assets/mark.svg?v=p1" type="image/svg+xml">
<link rel="preload" href="directory/assets/fonts/Mukta-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="directory/directory.css?v=p1">
<link rel="stylesheet" href="landing.css">
<script>try{{var t=localStorage.getItem('gtn-theme');if(t)document.documentElement.setAttribute('data-theme',t)}}catch(e){{}}</script>
</head>
<body class="landing">
{d.SPRITE}
<a class="skip" href="#work">Skip to the projects</a>
<header class="top"><div class="wrap bar">
  <a class="brand" href="./" aria-label="GovTech Nepal, home">{d.LOGO}</a>
  <div class="tools"><a class="lnk" href="directory/">Directory</a>{nav_poll}<a class="lnk" href="{SITE}">GovTech Nepal home</a><a class="lnk" href="{GITHUB}" rel="noopener" target="_blank">GitHub</a>
  <button class="theme-btn" type="button" aria-pressed="false" aria-label="Dark mode" title="Toggle dark mode">{d.ICON["moon"]}</button></div>
</div></header>

<main>
<section class="hero"><div class="wrap hero-in">
  <div class="hero-text">
    <p class="eyebrow">GovTech Nepal <span lang="ne">गभटेक नेपाल</span></p>
    <h1>Open-source technology for Nepal's public sector</h1>
    <p class="lead">GovTech Nepal is a community hub for open-source projects that help public offices work better: in Nepali, on software everyone can inspect, improve and own.</p>
    <p class="cta"><a class="btn primary" href="directory/">{d.ICON["search"]}Open the directory</a>{'<a class="btn ghost" href="#poll">' + d.ICON["thumb"] + 'Vote in the poll</a>' if poll else ''}</p>
  </div>
  <div class="hero-art" aria-hidden="true">
    <svg viewBox="0 0 360 250" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <rect x="34" y="26" width="292" height="198" rx="16" stroke="#F7F5F0" stroke-width="2.6"/>
      <path d="M34 60h292" stroke="#F7F5F0" stroke-width="2.6"/>
      <circle cx="56" cy="43" r="4" fill="#DC143C"/><circle cx="72" cy="43" r="4" fill="#9DB8FF"/><circle cx="88" cy="43" r="4" fill="#F7F5F0"/>
      <rect x="54" y="78" width="120" height="58" rx="10" fill="#F7F5F0"/>
      <g stroke="#003893" stroke-width="2.4"><path d="M70 104 92 93l22 11"/><path d="M76 106v16M86 106v16M98 106v16M108 106v16M70 124h44"/></g>
      <path d="M126 98h34M126 110h24" stroke="#003893" stroke-width="2.4"/>
      <rect x="186" y="78" width="120" height="58" rx="10" stroke="#9DB8FF" stroke-width="2.2"/>
      <path d="M204 98h56M204 110h84M204 122h40" stroke="#9DB8FF" stroke-width="2.2"/>
      <rect x="54" y="150" width="252" height="56" rx="10" stroke="#9DB8FF" stroke-width="2.2"/>
      <rect x="70" y="164" width="150" height="8" rx="4" fill="#DC143C"/><rect x="70" y="180" width="96" height="8" rx="4" fill="#9DB8FF"/><rect x="70" y="196" width="0" height="0"/>
      <g transform="translate(250 160)" stroke="#F7F5F0" stroke-width="2.4"><path d="M8 16v16H2V16h6z"/><path d="M8 16l7-13a4 4 0 0 1 5 4l-1 7h10a3.500 3.500 0 0 1 3.300 4.600L29 29.500A4 4 0 0 1 25.200 32H8"/></g>
    </svg>
  </div>
</div></section>

<section class="work" id="work"><div class="wrap">
  <article class="feature">
    <div class="f-head"><span class="ico big c-federal">{d.ICON["federal"]}</span>
      <div><p class="tagline">Live <span class="dot"></span> checked {read_on}</p>
      <h2>Nepal Government Directory</h2><p class="f-ne" lang="ne">नेपाल सरकारका कार्यालय, सम्पर्क व्यक्ति र टेलिफोन निर्देशिका</p></div></div>
    <p class="f-lead">Websites, phone numbers, spokespersons, information officers, complaint channels and social media of government offices, copied from the offices' own sites and from official lists.</p>
    <ul class="f-stats"><li><b>{len(offices)}</b><span>offices listed</span></li><li><b>{n_live}</b><span>read live on their own site</span></li>
      <li><b>{meta["people"]}</b><span>named focal persons</span></li><li><b>{n_lines}</b><span>phone lines</span></li></ul>
    <div class="levels">{levels}</div>
    <p class="cta"><a class="btn primary" href="directory/">{d.ICON["search"]}Open the directory</a><a class="btn line" href="directory/?view=phones">{d.ICON["phone"]}Phone list</a>
      <a class="btn line" href="directory/data/directory.json">{d.ICON["download"]}Open data</a></p>
  </article>
</div></section>

{poll}

<section class="about"><div class="wrap">
  <p class="disc">GovTech Nepal is an independent, open-source community project. It is not affiliated with the Government of Nepal. More on the <a href="{SITE}" rel="noopener" target="_blank">GovTech Nepal site</a>, code on <a href="{GITHUB}" rel="noopener" target="_blank">GitHub</a>.</p>
</div></section>
</main>

<footer class="foot"><div class="wrap fbar">
  <a class="brand sm" href="./" aria-label="GovTech Nepal">{d.LOGO}</a>
  <p>GovTech Nepal <span class="sep">|</span> Niraj Bhusal</p>
  <p class="muted">Open-source technology for public service.</p>
</div></footer>
<script src="landing.js" defer></script>{'<script src="directory/poll.js" defer></script>' if poll else ''}
</body>
</html>
'''
    page = page.replace("3.500 3.500", "3.5 3.5")
    assert "\u2014" not in page
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote index.html", len(page), "bytes; poll shown:", bool(poll))


if __name__ == "__main__":
    main()
