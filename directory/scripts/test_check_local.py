"""Run with python3 -m unittest discover -s directory/scripts -p test_check_local.py"""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import check_local


class LocalCardsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "cards.csv"
        self.path.write_text(
            'id,category,name,name_en,kind,district,province\n'
            'a,local,"नगर, एक",Municipality in Hill district,Municipality,Hill,East\n'
            'b,local,दुई,Municipality in Hill district,Municipality,Hill,East\n'
            'c,local,तीन,Town Municipality,Municipality,Hill,East\n'
            'd,local,चार,Municipality in Lake district,Municipality,Lake,West\n'
            'e,district,पाँच,District office,Office,Hill,East\n',
            encoding="utf-8-sig",
        )
        self.cards = check_local.read_cards(self.path)
        self.districts = [
            {"province": "East", "district": "Hill", "local_levels": {"Municipality": ["a", "b", "c"]}},
            {"province": "West", "district": "Lake", "local_levels": {"Municipality": ["d"]}},
        ]

    def test_generic_names_are_informational(self):
        check_local.check_index(self.cards, self.districts)
        out = io.StringIO()
        with redirect_stdout(out):
            check_local.report(self.cards.values())
        self.assertIn("Local cards: 4 | Generic English names: 3", out.getvalue())
        self.assertIn("Cards sharing a generic name: 2", out.getvalue())

    def test_district_lists_only_generic_names(self):
        out = io.StringIO()
        with redirect_stdout(out):
            check_local.report(self.cards.values(), "hILL")
        lines = out.getvalue().splitlines()[1:]
        self.assertEqual([line.split("\t")[0] for line in lines], ["a", "b"])
        self.assertIn("नगर, एक", lines[0])

    def test_unknown_district(self):
        with self.assertRaisesRegex(ValueError, "unknown district"):
            check_local.report(self.cards.values(), "Unknown")

    def test_bad_card_ids(self):
        original = self.path.read_text(encoding="utf-8-sig")
        for key in (" ", "b"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "blank or duplicate ID"):
                self.path.write_text(original.replace("a,local,", key + ",local,"), encoding="utf-8")
                check_local.read_cards(self.path)

    def test_missing_extra_and_repeated_index_entries(self):
        for ids, message in [
            (["a", "b"], "missing"),
            (["a", "b", "c", "e"], "no matching"),
            (["a", "b", "c", "a"], "repeats"),
        ]:
            self.districts[0]["local_levels"]["Municipality"] = ids
            with self.subTest(ids=ids), self.assertRaisesRegex(ValueError, message):
                check_local.check_index(self.cards, self.districts)

    def test_malformed_index(self):
        for levels in (None, [], {"Municipality": "abc"}):
            self.districts[0]["local_levels"] = levels
            with self.subTest(levels=levels), self.assertRaisesRegex(ValueError, "Hill: expected"):
                check_local.check_index(self.cards, self.districts)

    def test_district_province_and_kind_must_match(self):
        for field in ("district", "province", "kind"):
            cards = dict(self.cards, a={**self.cards["a"], field: "Other"})
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "a: cards.csv"):
                check_local.check_index(cards, self.districts)
