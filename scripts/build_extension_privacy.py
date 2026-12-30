#!/usr/bin/env python3
"""Builds extension/privacy/index.html: the privacy policy of the GovTech Nepal browser extension.
Header, icons and footer are taken from the landing page so the look stays the same.
Styles, script, icon and fonts are packed in, so the one file works at govtechnepal.com/extension/privacy/ and here.
Needs: pip install fonttools brotli."""
import base64
import io
import os
import re
import string

from fontTools import subset

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISSUES = "https://github.com/nirajbhusal/GovTech/issues"

src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
sprite = re.search(r'<svg xmlns="http://www.w3.org/2000/svg" style="position:absolute.*?</svg>', src, re.S).group(0)
header = re.search(r'<header class="top">.*?</header>', src, re.S).group(0)
footer = re.search(r'<footer class="foot">.*?</footer>', src, re.S).group(0)


SITE = "https://govtechnepal.com/"


def up(html):
    """Point the landing page's own links at govtechnepal.com, so the one file works at any address."""
    html = html.replace('href="./"', f'href="{SITE}"').replace('href="directory/"', f'href="{SITE}directory.html"')
    return html.replace("https://govtechnepal.github.io/", SITE)


def font_uri(path, text):
    """The font cut down to the page's own letters, as a data address."""
    opt = subset.Options()
    opt.flavor, opt.layout_features = "woff2", ["*"]
    font = subset.load_font(path, opt)
    cut = subset.Subsetter(opt)
    cut.populate(text=text)
    cut.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return "data:font/woff2;base64," + base64.b64encode(buf.getvalue()).decode()


BODY = f"""
<main>
<section class="policy"><div class="wrap">
  <p class="eyebrow">Browser extension <span lang="ne">ब्राउजर एक्सटेन्सन</span></p>
  <h1>Privacy policy</h1>
  <p class="lead">GovTech Nepal, the browser extension, version 1.2.0. Dated 29 December 2026.</p>

  <div class="card key">
    <h2>In short</h2>
    <p>The extension does not collect, share or sell any personal data. Your searches run inside your browser. It goes online for two things only: newer directory data from govtechnepal.com, and the day's exchange rates from Nepal Rastra Bank.</p>
  </div>

  <div class="grid">
    <div class="card">
      <h2>What the extension does</h2>
      <p>It is the GovTech Nepal directory in your toolbar: Nepal's government offices, everyday services, postal codes, policies and budget lines. You can also type <b>np</b> and a space in the address bar. The whole directory is packed inside the extension, so it works offline and what you type in the search is not sent anywhere.</p>
    </div>
    <div class="card">
      <h2>Permissions</h2>
      <p>It asks for no Chrome permissions and no access to the websites you visit. It cannot read your pages, your browsing history, your bookmarks or your files.</p>
    </div>
    <div class="card">
      <h2>When it goes online</h2>
      <p>When your browser starts or you use the extension, and at most every ten minutes, it checks govtechnepal.com for newer directory data and downloads the parts that changed. Opening the Services page asks Nepal Rastra Bank's website for the day's exchange rates. These requests carry no name, account, search or identifier of yours. As with any visit to a website, the server sees your internet address; govtechnepal.com is hosted by GitHub.</p>
    </div>
    <div class="card">
      <h2>What stays on your device</h2>
      <p>The language you pick, the light or dark design, your last five searches, the day's exchange rates while the window is open, and a copy of the newer directory data. You can clear the searches from the search box. Removing the extension removes all of it.</p>
    </div>
    <div class="card">
      <h2>What it does not have</h2>
      <p>No account or sign-in, no analytics, no advertising, no tracking and no cookies. Every script it runs is inside the package; what it downloads is data.</p>
    </div>
    <div class="card">
      <h2>Sites you open from it</h2>
      <p>A result, a share button or a link to suggest a correction takes you to another website or app, such as a government office's site. Those are run by others and handle your visit under their own rules. Installing from the Chrome Web Store is handled by Google under its own policy.</p>
    </div>
  </div>

  <div class="card">
    <h2>Who makes it</h2>
    <p>GovTech Nepal is an independent, open-source community project. It is not a government office and is not affiliated with the Government of Nepal. Ask a question or report a problem by opening an issue on <a href="{ISSUES}" rel="noopener" target="_blank">GovTech Nepal's GitHub</a>.</p>
  </div>
</div></section>
</main>
"""

CSS = """
.policy{padding:2.6rem 0 3rem}
.policy .eyebrow{color:var(--link);font-weight:600;letter-spacing:.04em;text-transform:uppercase;font-size:.85rem;margin:0 0 .4rem}
.policy .eyebrow span{text-transform:none;letter-spacing:0;color:var(--muted);margin-left:.4rem}
.policy h1{font-family:Khand,Mukta,sans-serif;font-size:clamp(2rem,5vw,2.8rem);line-height:1.1;margin:0 0 .5rem;color:var(--text)}
.policy .lead{color:var(--muted);margin:0 0 1.4rem;max-width:70ch}
.policy .card{border:1px solid var(--line);border-radius:14px;padding:1rem 1.15rem;background:var(--surface);margin:0 0 .9rem}
.policy .card h2{font-size:1.08rem;margin:0 0 .35rem;color:var(--text)}
.policy .card p{margin:0;line-height:1.6;max-width:75ch}
.policy .card.key{border-left:4px solid var(--primary)}
.policy .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:.9rem;margin:0 0 .9rem}
.policy .grid .card{margin:0}
.policy a{color:var(--link)}
"""

def read(*parts):
    return open(os.path.join(ROOT, *parts), encoding="utf-8").read()


letters = "".join(sorted(set(re.sub(r"<[^>]+>", " ", up(header) + BODY + up(footer)) + string.printable)))
BASE = re.sub(r"url\((assets/fonts/[^)]+)\)", lambda m: "url(" + font_uri(os.path.join(ROOT, "directory", m[1]), letters) + ")",
              read("directory", "directory.css")) + read("landing.css")
ICON = "data:image/svg+xml;base64," + base64.b64encode(read("directory", "assets", "mark.svg").encode()).decode()
JS = read("landing.js")

page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Privacy policy · GovTech Nepal extension</title>
<meta name="description" content="Privacy policy of the GovTech Nepal browser extension. It collects no personal data, and searches run inside your browser.">
<meta name="theme-color" content="#0B1530">
<link rel="canonical" href="{SITE}extension/privacy/">
<link rel="icon" href="{ICON}" type="image/svg+xml">
<style>{BASE}{CSS}</style>
<script>try{{var t=localStorage.getItem('gtn-theme');if(t)document.documentElement.setAttribute('data-theme',t)}}catch(e){{}}</script>
</head>
<body class="landing">
{sprite}
{up(header).replace('<a class="skip"', '<a class="skip"')}
{BODY}
{up(footer)}
<script>{JS}</script>
</body>
</html>
"""
out = os.path.join(ROOT, "extension", "privacy", "index.html")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w", encoding="utf-8").write(page)
print("wrote", out, len(page), "bytes")
