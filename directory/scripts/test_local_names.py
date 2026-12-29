"""Offline checks for the local government English labels."""

import csv
import unittest
from pathlib import Path

import merge


def placeholder(row):
    return dict(id=row["id"], cat="local", group=row["group"], district=row["district"],
                name_ne=row["name_ne"], name_en_source="translation",
                name_en=row["group"] + " in " + row["district"] + " district")


class LocalNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (Path(merge.R) / "local" / "english-names.csv").open(encoding="utf-8", newline="") as f:
            cls.rows = list(csv.DictReader(f))

    def test_evidence_and_attribution(self):
        offices = [placeholder(row) for row in self.rows]
        merge.apply_local_names(offices)
        for o, row in zip(offices, self.rows):
            with self.subTest(office=o["id"]):
                self.assertTrue(row["name_en"] and row["evidence"])
                self.assertEqual(o["name_en"], row["name_en"] + ", " + row["district"])
                if row["source"] == "site":
                    self.assertEqual(o["name_en_source"], "site")
                else:
                    self.assertRegex(row["code"], r"^[0-9]{5}$")
                    self.assertIn(".gov.np/", row["evidence"])
                    self.assertEqual(o["name_en_source"], "translation")

    def test_leave_other_names_and_changed_offices_alone(self):
        original = placeholder(self.rows[0])
        for changes in ({"id": "another"}, {"cat": "district"}, {"name_ne": "नयाँ नाम"},
                        {"name_en": "Already named"}, {"name_en_source": "site"},
                        {"district": "New", "name_en": original["group"] + " in New district"},
                        {"group": "Town", "name_en": "Town in " + original["district"] + " district"}):
            with self.subTest(changes=changes):
                office = dict(original, **changes)
                merge.apply_local_names([office])
                self.assertEqual(office, dict(original, **changes))

    def test_same_name_in_two_districts(self):
        offices = [placeholder(r) for r in self.rows if r["name_en"] == "Bishnupur Rural Municipality"]
        merge.apply_local_names(offices)
        self.assertEqual({o["name_en"] for o in offices}, {
            "Bishnupur Rural Municipality, Saptari", "Bishnupur Rural Municipality, Siraha"})


if __name__ == "__main__":
    unittest.main()
