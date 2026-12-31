"""Offline tests for local level English names and their sources."""

import csv
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import reads


def placeholder(row):
    return dict(id=row["id"], cat="local", group=row["kind"], district=row["district"],
                name_ne=row["name_ne"], name_en_source="translation", status="listed",
                name_en=row["kind"] + " in " + row["district"] + " district", phones=[])


class LocalNames(unittest.TestCase):
    def setUp(self):
        # Isolate the list fallback from site reads and keep generated files out of the checkout.
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(reads.R) / "english-names.csv"
        shutil.copy(path, tmp.name)
        with path.open(encoding="utf-8", newline="") as f:
            self.rows = list(csv.DictReader(f))
        local = patch.object(reads, "R", tmp.name)
        local.start()
        self.addCleanup(local.stop)

    def apply(self, offices):
        by = {o["id"]: o for o in offices}
        reads.apply(by, [], None, {}, None)
        return by

    def test_list_names_match_exported_cards(self):
        offices = self.apply([placeholder(row) for row in self.rows])
        self.assertTrue(offices)
        self.assertEqual(len(offices), len(self.rows), "Duplicate ID in english-names.csv")
        cards = Path(__file__).resolve().parents[1] / "data" / "cards.csv"
        with cards.open(encoding="utf-8-sig", newline="") as f:
            local = {c["id"]: c for c in csv.DictReader(f) if c["category"] == "local"}
        for oid, office in offices.items():
            with self.subTest(office=oid):
                card = local[oid]
                self.assertEqual(office["name_en_source"], "list")
                self.assertEqual((office["name_ne"], office["district"], office["group"], office["name_en"]),
                                 (card["name"], card["district"], card["kind"], card["name_en"]))

    def test_site_name_wins(self):
        office = placeholder(self.rows[0])
        office.update(name_en_source="site", name_en="Office's own spelling")
        self.apply([office])
        self.assertEqual((office["name_en_source"], office["name_en"]), ("site", "Office's own spelling"))

    def test_changed_identity_stops_the_merge(self):
        for field in ("name_ne", "district", "group"):
            with self.subTest(field=field):
                office = placeholder(self.rows[0])
                office[field] += " changed"
                with self.assertRaisesRegex(SystemExit, "english-names.csv no longer fits"):
                    self.apply([office])

    def test_same_name_in_two_districts(self):
        offices = [placeholder(r) for r in self.rows if r["name_en"] == "Bishnupur Rural Municipality"]
        self.apply(offices)
        self.assertEqual({o["name_en"] for o in offices}, {
            "Bishnupur Rural Municipality, Saptari", "Bishnupur Rural Municipality, Siraha"})


if __name__ == "__main__":
    unittest.main()
