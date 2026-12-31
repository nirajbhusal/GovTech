"""Offline tests for the public office contact check."""

import io
import json
import unittest
from contextlib import redirect_stdout
from email.message import Message
from unittest.mock import Mock, patch

import verify_contacts as check

URL = "https://example.gov.np/contact"


def office(**changes):
    return dict({
        "id": "example", "website": "http://example.gov.np/", "status": "live",
        "sources": [URL], "note": "", "phones": [{"number": "०६६-५२०१३३"}],
        "toll_free": [], "emails": [{"email": "info@example.gov.np"}],
    }, **changes)


class ContactTests(unittest.TestCase):
    def test_local_and_country_formats(self):
        for text in ("०६६–५२०१३३", "00977-066-520133", "(+९७७)-६६-५२०१३३", "+977 66 520133"):
            with self.subTest(text=text):
                self.assertEqual(check.phone(text), "066520133")
        self.assertEqual(check.phone("9771234567"), "9771234567")
        for text in ("1111", "520133", "066520133/34", "066520133 ext 1", "+1 066520133"):
            self.assertIsNone(check.phone(text))

    def test_multi_page_evidence_and_deduplication(self):
        urls = [URL, URL, URL + "/en"]
        read = Mock(side_effect=["<p>INFO&#64;example.gov.np.</p>", "<p>०६६-५२०१३३ ०६६-५२०२५५</p>"])
        result = check.verify(office(sources=urls), read)
        self.assertEqual(read.call_count, 2)
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["fields"], {"phones[0]": urls[-1], "emails[0]": URL})
        self.assertNotIn("info@", json.dumps(result))

    def test_hours_after_number_are_separate(self):
        row = office(emails=[])
        result = check.verify(row, lambda _: "०६६-५२०१३३ २४सैं घण्टा")
        self.assertEqual(result["status"], "matched")

    def test_no_matches_from_partial_values_or_hidden_text(self):
        page = """
        <script>info@example.gov.np</script><style>066520133</style>
        <div hidden><div>keep hidden</div>info@example.gov.np</div>
        <span style="display: none">066520133</span>
        <td>066</td><td>520133</td><p>0066520133</p>
        <p>other-info@example.gov.np info@example.gov.np123 info@example.gov.np-ab
        info@example.gov.np@other.com</p><a href="?q=066520133">more</a>
        """
        result = check.verify(office(), lambda _: page)
        self.assertEqual(result["status"], "review")
        self.assertEqual(set(result["fields"].values()), {"not seen"})

    def test_manual_review_for_list_values_and_short_codes(self):
        row = office(matched=False, note="The phone on this card comes from the official list.",
                     toll_free=[{"number": "1234"}])
        result = check.verify(row, lambda _: "066520133, 1234, info@example.gov.np")
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["fields"]["phones[0]"], "manual")
        self.assertEqual(result["fields"]["toll_free[0]"], "manual")
        self.assertEqual(result["fields"]["emails[0]"], URL)

    def test_partial_cards_stay_partial(self):
        read = Mock(return_value="066520133, info@example.gov.np")
        self.assertEqual(check.verify(office(matched=False), read)["status"], "skipped")
        read.assert_not_called()
        row = office(matched=False, note="The office head on this card comes from the parent office's list.")
        self.assertEqual(check.verify(row, read)["status"], "review")

    def test_unavailable_pages_are_inconclusive(self):
        for read in (Mock(side_effect=TimeoutError), Mock(return_value="<p>Please sign in</p>")):
            self.assertEqual(check.verify(office(), read)["status"], "inconclusive")
        read = Mock(side_effect=["info@example.gov.np", OSError()])
        result = check.verify(office(sources=[URL, URL + "/more"]), read)
        self.assertEqual(result["fields"]["emails[0]"], URL)
        self.assertEqual(result["fields"]["phones[0]"], "inconclusive")

    def test_skip_unverified_or_ineligible_sources_without_a_request(self):
        read = Mock()
        for row in (office(status="listed"), office(status="unconfirmed"),
                    office(phones=[], emails=[]), office(sources=[])):
            self.assertEqual(check.verify(row, read)["status"], "skipped")
        for url in ("http://example.gov.np/", "https://different.gov.np/", "https://example.gov.np:444/",
                    "https://user@example.gov.np/", "https://example.gov.np.invalid/", "https://127.0.0.1/"):
            self.assertEqual(check.verify(office(sources=[url]), read)["status"], "skipped")
        read.assert_not_called()

    @patch("verify_contacts.http.client.HTTPSConnection")
    def test_refuse_redirects_oversize_and_non_html(self, connection):
        conn = connection.return_value
        response = conn.getresponse.return_value
        for code, mime, body in [(302, "text/html", b""), (200, "application/pdf", b""),
                                 (200, "text/html", b"x" * (check.LIMIT + 1))]:
            response.status = code
            response.headers = Message()
            response.headers["Content-Type"] = mime
            response.read.return_value = body
            with self.assertRaises(ValueError):
                check.fetch(URL)
        self.assertEqual(conn.request.call_count, 3)
        self.assertEqual(conn.close.call_count, 3)

    @patch("verify_contacts.fetch", return_value="066520133, info@example.gov.np")
    def test_cli_outputs_one_record_per_office(self, fetch):
        out = io.StringIO()
        with patch.object(check, "DATA") as data, redirect_stdout(out):
            data.read_text.return_value = json.dumps({"offices": [office()]})
            with patch("sys.argv", ["verify_contacts.py", "example", "example"]):
                check.main()
        fetch.assert_called_once_with(URL)
        self.assertEqual(json.loads(out.getvalue())["status"], "matched")
