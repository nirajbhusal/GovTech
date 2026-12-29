"""Offline checks for the directory website monitor."""

import ssl
import unittest
from datetime import datetime, timedelta
from unittest.mock import ANY, patch

import monitor_sites as monitor

URL = "https://example.gov.np/contact"
OFFICES = [{"id": "example", "website": URL}]


class SelectionTests(unittest.TestCase):
    def test_deduplicate_before_applying_limit(self):
        self.assertEqual(monitor.selected(OFFICES, ["example"] * 21), [("example", URL)])

    def test_explicit_known_ids_required(self):
        for ids in ([], ["unknown"], ["example", "unknown"]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                monitor.selected(OFFICES, ids)

    def test_limit_unique_offices(self):
        rows = [{"id": str(i), "website": f"https://office{i}.gov.np/"} for i in range(21)]
        ids = [row["id"] for row in rows]
        self.assertEqual(len(monitor.selected(rows, ids[:20])), 20)
        with self.assertRaises(ValueError):
            monitor.selected(rows, ids)

    def test_reject_invalid_websites(self):
        for website in ("", "http://example.gov.np/", "https://example.org/", "https:///contact",
                        "https://127.0.0.1/", "https://notgov.np/", "https://-label.gov.np/",
                        "https://example.gov.np.invalid/", "https://user:pass@example.gov.np/",
                        "https://example.gov.np:444/", URL + "?x=1", URL + "#section"):
            with self.subTest(website=website), self.assertRaises(ValueError):
                monitor.selected([{"id": "example", "website": website}], ["example"])


class ObservationTests(unittest.TestCase):
    def check_result(self, record, result, status):
        self.assertEqual(record["result"], result)
        self.assertEqual(record["http_status"], status)
        checked = datetime.fromisoformat(record["checked_at"].replace("Z", "+00:00"))
        self.assertEqual(checked.utcoffset(), timedelta(0))

    def test_http_status_without_reading_body_or_following_redirects(self):
        cases = {200: "ok", 301: "redirect", 302: "redirect", 403: "restricted",
                 404: "broken_link", 410: "broken_link", 429: "rate_limited", 503: "server_error"}
        for status, result in cases.items():
            with self.subTest(status=status), patch("http.client.HTTPSConnection") as connection:
                conn = connection.return_value
                response = conn.getresponse.return_value
                response.status = status
                destination = "https://elsewhere.invalid/private"
                response.headers = {"Location": destination}
                response.getheader.return_value = destination
                record = monitor.observe(URL)
                self.check_result(record, result, status)
                self.assertNotIn("elsewhere.invalid", str(record))
                connection.assert_called_once_with("example.gov.np", timeout=10)
                conn.request.assert_called_once_with("GET", "/contact", headers=ANY)
                response.read.assert_not_called()
                response.close.assert_called_once_with()
                conn.close.assert_called_once_with()

    def test_request_errors(self):
        expired = ssl.SSLCertVerificationError()
        expired.verify_code = 10
        untrusted = ssl.SSLCertVerificationError()
        untrusted.verify_code = 20
        for error, result in ((TimeoutError(), "timeout"), (expired, "expired_certificate"),
                              (untrusted, "certificate_error"), (ssl.SSLError(), "tls_error"),
                              (OSError(), "network_error")):
            with self.subTest(result=result), patch("http.client.HTTPSConnection") as connection:
                conn = connection.return_value
                conn.request.side_effect = error
                self.check_result(monitor.observe(URL), result, None)
                conn.close.assert_called_once_with()

    @patch("monitor_sites.observe", return_value={"result": "ok"})
    @patch("monitor_sites.time.sleep")
    def test_shared_link_checked_once_and_each_office_reported(self, sleep, observe):
        rows = monitor.monitor([("one", URL), ("two", URL), ("three", URL + "/en")])
        self.assertEqual([row["id"] for row in rows], ["one", "two", "three"])
        self.assertEqual(observe.call_count, 2)
        sleep.assert_called_once_with(2)


if __name__ == "__main__":
    unittest.main()
