"""Tests for the dial links: python3 -m unittest discover -s directory/scripts -p test_tel_href.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge import tel_href  # noqa: E402


class TelHref(unittest.TestCase):
    def check(self, cases):
        for written, want in cases.items():
            with self.subTest(written=written):
                self.assertEqual(tel_href(written), want)

    def test_977_without_area_code_is_not_linked(self):
        self.check({"+९७७ ५३६१७१२": "", "+९७७- ४११५६७८": "", "+977-560044": "", "+977-560666": ""})

    def test_range_of_lines_is_not_linked(self):
        self.check({"+92-51-2610317-18": "", "०१-४११७१९२-१९९": "", "082591175-76": ""})

    def test_plain_numbers_keep_their_link(self):
        self.check({
            "+977-01-5719550": "+97715719550",
            "९७७ ०१-४५६५२५१": "+97714565251",
            "+९७७२४४१२१३३": "+97724412133",
            "+९७७९८५२६६२१३३": "+9779852662133",
            "067-420141": "067420141",
            "०१-४५६११७७": "014561177",
            "9857620824": "9857620824",
            "1618-01-5010015": "1618015010015",
            "१११५": "1115",
            "+351-213011308": "+351213011308",
        })

    def test_landline_without_area_code_stays_unlinked(self):
        self.check({"4200082": "", "9851275611,01-4200537": ""})


if __name__ == "__main__":
    unittest.main()
