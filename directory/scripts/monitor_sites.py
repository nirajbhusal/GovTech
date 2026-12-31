"""Record availability of selected links from the directory without editing any cards."""

import argparse
import http.client
import json
import re
import ssl
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

DATA = Path(__file__).resolve().parent.parent / "data" / "directory.json"
HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+gov\.np")
LIMIT = 20


def selected(offices, ids):
    """Validate the entire selection before making the first request."""
    ids = list(dict.fromkeys(ids))
    if not 1 <= len(ids) <= LIMIT:
        raise ValueError(f"Select 1 to {LIMIT} distinct office IDs.")
    links = {o["id"]: o["website"] for o in offices}
    targets = []
    for key in ids:
        if key not in links or not re.fullmatch(r"[a-zA-Z0-9_-]+", key):
            raise ValueError("Unknown or invalid office ID. Check data/directory.json.")
        url = links[key] or ""
        page = urlsplit(url)
        if (page.scheme != "https" or not HOST.fullmatch(page.netloc)
                or not re.fullmatch(r"/[a-zA-Z0-9._~/-]*", page.path or "/")
                or url != "https://" + page.netloc + page.path):
            raise ValueError(f"{key} needs a plain HTTPS link on a .gov.np host.")
        targets.append((key, url))
    return targets


def classify(status):
    if 200 <= status < 300:
        return "ok"
    if status in (301, 302, 303, 307, 308):
        return "redirect"
    if status in (404, 410):
        return "broken_link"
    if status in (401, 403):
        return "restricted"
    if status == 429:
        return "rate_limited"
    if 500 <= status < 600:
        return "server_error"
    return "other_response"


def observe(url):
    """One normal GET for a validated link. Stop at the headers, including on redirects."""
    page = urlsplit(url)
    checked = datetime.now(timezone.utc).isoformat(timespec="seconds")
    status = None
    conn = http.client.HTTPSConnection(page.netloc, timeout=10)
    try:
        conn.request("GET", page.path or "/", headers={"User-Agent": "GovTechNepal-LinkCheck/1.0"})
        response = conn.getresponse()
        status = response.status
        result = classify(status)
        response.close()
    except TimeoutError:
        result = "timeout"
    except ssl.SSLCertVerificationError as exc:
        result = "expired_certificate" if getattr(exc, "verify_code", None) == 10 else "certificate_error"
    except ssl.SSLError:
        result = "tls_error"
    except (OSError, http.client.HTTPException):
        result = "network_error"
    finally:
        conn.close()
    return {"checked_at": checked, "result": result, "http_status": status}


def monitor(targets):
    seen = {}
    rows = []
    for key, url in targets:
        if url not in seen:
            if seen:
                time.sleep(2)
            seen[url] = observe(url)
        rows.append({"id": key, "website": url, **seen[url]})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", help="Comma-separated office IDs from data/directory.json")
    parser.add_argument("--dry-run", action="store_true", help="Print the selected links without contacting them")
    args = parser.parse_args()
    offices = json.loads(DATA.read_text(encoding="utf-8"))["offices"]
    try:
        targets = selected(offices, [key.strip() for key in args.ids.split(",")])
    except ValueError as exc:
        parser.error(str(exc))
    if args.dry_run:
        rows = [{"id": key, "website": url} for key, url in targets]
    else:
        rows = monitor(targets)
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
