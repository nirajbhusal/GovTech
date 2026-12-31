"""Check selected offices' published contact details against their recorded HTTPS pages."""

import argparse
import http.client
import json
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

DATA = Path(__file__).resolve().parent.parent / "data" / "directory.json"
LIMIT = 2 * 1024 * 1024
DEV = str.maketrans("०१२३४५६७८९–—‑", "0123456789---", "\u200b\u200c\u200d\ufeff")
EMAIL = re.compile(r"(?<![\w.@%+'!-])[\w.+%-]+@[a-z0-9.-]+\.[a-z]{2,}(?![\w@-]|\.[a-z0-9])",
                   re.I | re.ASCII)
NUMBER = re.compile(r"(?<![\w+])\(?\+?[0-9](?:[ \t()\-]*[0-9])+(?!\w)", re.ASCII)


def phone(value):
    """Compare whole numbers, allowing the local trunk zero or Nepal country code."""
    text = value.translate(DEV).strip()
    if not NUMBER.fullmatch(text):
        return None
    digits = re.sub(r"\D", "", text)
    intl = re.fullmatch(r"(?:00)?977(0?[1-9]\d{7}|9\d{9})", digits)
    if intl:
        digits = intl[1]
        if len(digits) == 8:
            digits = "0" + digits
    elif "+" in text:
        return None
    # Short codes, fragments, ranges and extensions need a person to check them.
    if re.fullmatch(r"0[1-9]\d{7}|9\d{9}|1\d{10,12}", digits):
        return digits


class Page(HTMLParser):
    """Inspect text nodes separately so adjacent cells cannot form a contact."""

    def __init__(self):
        super().__init__()
        self.hidden = []
        self.phones = set()
        self.emails = set()

    def handle_starttag(self, tag, attrs):
        if self.hidden:
            if tag == self.hidden[-1]:
                self.hidden.append(tag)
            return
        attrs = dict(attrs)
        if tag in ("input", "img", "br", "meta", "link", "hr", "source", "wbr"):
            return
        if (tag in ("script", "style", "template", "noscript", "head")
                or "hidden" in attrs or attrs.get("aria-hidden") == "true"
                or re.search(r"(display\s*:\s*none|visibility\s*:\s*hidden)", attrs.get("style") or "", re.I)):
            self.hidden.append(tag)

    def handle_endtag(self, tag):
        if self.hidden and tag == self.hidden[-1]:
            self.hidden.pop()

    def handle_data(self, data):
        if self.hidden:
            return
        text = data.translate(DEV).replace("\xa0", " ").lower()
        self.emails.update(EMAIL.findall(text))
        # A following description such as "२४सैं घण्टा" starts a new token.
        text = re.sub(r"(?<=\s)[0-9]{1,2}(?=[\u0900-\u094f])", ",", text)
        for match in NUMBER.finditer(EMAIL.sub(",", text)):
            number = phone(match.group())
            if number:
                self.phones.add(number)
            else:
                # Some offices separate complete numbers with just a space.
                parts = [phone(s) for s in match.group().split()]
                if len(parts) > 1 and all(parts):
                    self.phones.update(parts)


def eligible(office, url):
    """Only recorded HTTPS sources on the office's own government host."""
    try:
        page = urlsplit(url)
        host = urlsplit(office["website"]).hostname
    except ValueError:
        return False
    return (url.isascii() and page.scheme == "https" and page.netloc == host
            and bool(re.fullmatch(r"(?:[a-z0-9-]+\.)+gov\.np", page.netloc))
            and not page.query and not page.fragment and not page.path.startswith("//"))


def fetch(url):
    # HTTPSConnection checks certificates and does not follow redirects.
    page = urlsplit(url)
    conn = http.client.HTTPSConnection(page.hostname, timeout=10)
    try:
        conn.request("GET", page.path or "/", headers={
            "User-Agent": "GovTechNepal-ContactCheck/1.0 (+https://github.com/nirajbhusal/GovTech)",
            "Accept": "text/html",
        })
        response = conn.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "text/html":
            raise ValueError("expected a 200 HTML page")
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("page too large")
        return data.decode("utf-8-sig")
    finally:
        conn.close()


def contacts(office):
    # merge.py can retain some fields from a parent list on an otherwise live card.
    listed = re.search(r"The ([^.]+) on this card comes? from the [^.]+ list\.", office["note"])
    for field in ("phones", "toll_free", "emails"):
        email = field == "emails"
        for index, item in enumerate(office[field]):
            value = item["email"].lower() if email else phone(item["number"])
            if office.get("matched") is False and not listed:
                value = None  # unclear which fields came directly from this office
            elif listed and ("email" if email else "phone") in listed[1]:
                value = None
            if email and value and not EMAIL.fullmatch(value):
                value = None
            yield f"{field}[{index}]", value


def verify(office, read=fetch):
    result = {"id": office["id"], "status": "skipped", "sources": {}, "fields": {}}
    if office["status"] != "live":
        result["reason"] = "no direct office reading"
        return result
    expected = dict(contacts(office))
    if not any(expected.values()):
        result["reason"] = "no comparable office contacts"
        return result
    found = {}
    for url in dict.fromkeys(office["sources"]):
        if not eligible(office, url):
            result["sources"][url] = "ineligible"
            continue
        try:
            page = Page()
            page.feed(read(url))
            page.close()
        except (OSError, http.client.HTTPException, ValueError) as exc:
            result["sources"][url] = type(exc).__name__
            continue
        if not (page.phones or page.emails):
            result["sources"][url] = "no contact text"
            continue
        result["sources"][url] = "read"
        for field, value in expected.items():
            if value in (page.emails if field.startswith("emails") else page.phones):
                found.setdefault(field, url)
        if all(not value or field in found for field, value in expected.items()):
            break
    if not result["sources"] or set(result["sources"].values()) <= {"ineligible"}:
        result["reason"] = "no eligible HTTPS source"
        return result
    incomplete = any(state != "read" for state in result["sources"].values())
    for field, value in expected.items():
        if not value:
            result["fields"][field] = "manual"
        elif field in found:
            result["fields"][field] = found[field]
        else:
            result["fields"][field] = "inconclusive" if incomplete else "not seen"
    if len(found) == len(expected) and office.get("matched") is False:
        result["status"] = "review"
        result["reason"] = "card still contains information from a list"
    elif len(found) == len(expected):
        result["status"] = "matched"
    elif "inconclusive" in result["fields"].values():
        result["status"] = "inconclusive"
    else:
        result["status"] = "review"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="+", help="office IDs from directory.json")
    args = parser.parse_args()
    offices = {o["id"]: o for o in json.loads(DATA.read_text(encoding="utf-8"))["offices"]}
    unknown = set(args.ids) - offices.keys()
    if unknown:
        parser.error("unknown office IDs: " + ", ".join(sorted(unknown)))

    last = {}

    def paced_read(url):
        host = urlsplit(url).hostname
        if host in last:
            time.sleep(max(0, last[host] + 2 - time.monotonic()))
        last[host] = time.monotonic()
        return fetch(url)

    for key in dict.fromkeys(args.ids):
        result = verify(offices[key], paced_read)
        result["checked_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
