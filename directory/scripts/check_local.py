"""Check the local government cards against the district index, offline."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def read_cards(path):
    local = {}
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f, strict=True)
        required = {"id", "category", "name", "name_en", "kind", "district", "province"}
        missing = required.difference(rows.fieldnames or [])
        if missing:
            raise ValueError(f"cards.csv missing columns: {', '.join(sorted(missing))}")
        for row in rows:
            if None in row or None in row.values():
                raise ValueError(f"cards.csv line {rows.line_num}: wrong column count")
            key = row["id"]
            if not key.strip() or key in seen:
                raise ValueError(f"cards.csv line {rows.line_num}: blank or duplicate ID {key!r}")
            seen.add(key)
            if row["category"] == "local":
                local[key] = row
    if not local:
        raise ValueError("cards.csv has no local governments")
    return local


def check_index(cards, districts):
    """Require one matching district index entry per local card, in both directions."""
    seen = set()
    for district in districts:
        levels = district["local_levels"]
        if not isinstance(levels, dict):
            raise ValueError(f"{district['district']}: expected local_levels grouped by kind")
        for kind, ids in levels.items():
            if not isinstance(ids, list):
                raise ValueError(f"{district['district']}: expected a list of IDs for {kind}")
            for key in ids:
                if key in seen:
                    raise ValueError(f"districts.json repeats local ID {key!r}")
                if key not in cards:
                    raise ValueError(f"districts.json has no matching local card for {key!r}")
                seen.add(key)
                expected = (district["province"], district["district"], kind)
                actual = tuple(cards[key][k] for k in ("province", "district", "kind"))
                if actual != expected:
                    raise ValueError(f"{key}: cards.csv has {actual}, districts.json has {expected}")
    missing = cards.keys() - seen
    if missing:
        raise ValueError(f"missing from districts.json: {', '.join(sorted(missing))}")


def report(cards, district=None):
    if district is not None:
        cards = [r for r in cards if r["district"].casefold() == district.strip().casefold()]
        if not cards:
            raise ValueError(f"unknown district: {district}")

    # merge.py uses this label until an office publishes a more specific English name.
    review = [r for r in cards if r["name_en"] == f"{r['kind']} in {r['district']} district"]
    counts = Counter(r["name_en"] for r in review)
    shared = [n for n in counts.values() if n > 1]
    print(f"Local cards: {len(cards)} | Generic English names: {len(review)} | "
          f"Cards sharing a generic name: {sum(shared)} | Shared labels: {len(shared)}")
    if district:
        for row in sorted(review, key=lambda r: r["id"]):
            print(f"{row['id']}\t{row['name']}\t{row['name_en']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--district", help="list cards with generic English names in this district")
    args = parser.parse_args()
    try:
        cards = read_cards(DATA / "cards.csv")
        districts = json.loads((DATA / "districts.json").read_text(encoding="utf-8"))["districts"]
        check_index(cards, districts)
        report(cards.values(), args.district)
    except (OSError, csv.Error, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"check_local: {exc}\n")


if __name__ == "__main__":
    main()
