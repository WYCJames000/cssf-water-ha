import json
import unittest
from pathlib import Path

from water_cs.api import ApiError, Bill, parse_bills, summarize

FIXTURE = Path(__file__).parent / "fixtures" / "bills.json"


def load_payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class ParseBillsTest(unittest.TestCase):
    def test_parses_plain_array(self):
        bills = parse_bills(json.dumps(load_payload()))
        self.assertEqual([b.month for b in bills], ["202606", "202608", "202610"])
        self.assertEqual(bills[-1].reading, 438.0)
        self.assertEqual(bills[-1].read_date, "2026-09-28")

    def test_parses_double_encoded_json(self):
        raw = json.dumps(json.dumps(load_payload()))
        self.assertEqual(len(parse_bills(raw)), 3)

    def test_skips_rows_without_month(self):
        payload = load_payload()
        payload.append({"WATERUSE": "1"})
        self.assertEqual(len(parse_bills(json.dumps(payload))), 3)

    def test_rejects_empty_body(self):
        with self.assertRaises(ApiError):
            parse_bills("  ")

    def test_rejects_non_array(self):
        with self.assertRaises(ApiError):
            parse_bills('{"Success": "false"}')

    def test_rejects_bad_number(self):
        payload = load_payload()
        payload[0]["WATERUSE"] = "abc"
        with self.assertRaises(ApiError):
            parse_bills(json.dumps(payload))

    def test_normalises_slash_date(self):
        payload = load_payload()
        payload[0]["READ_DATE"] = "2026-07-28"
        bills = parse_bills(json.dumps(payload))
        self.assertEqual(bills[0].read_date, "2026-07-28")

    def test_invalid_date_becomes_empty(self):
        payload = load_payload()
        payload[0]["READ_DATE"] = "not-a-date"
        bills = parse_bills(json.dumps(payload))
        self.assertEqual(bills[0].read_date, "")


class SummarizeTest(unittest.TestCase):
    def setUp(self):
        self.bills = parse_bills(json.dumps(load_payload()))

    def test_summary_fields(self):
        summary = summarize(self.bills)
        self.assertEqual(summary.total, 438.0)
        self.assertEqual(summary.last_usage, 14.0)
        self.assertEqual(summary.last_amount, 40.74)
        self.assertEqual(summary.owed, 12.5)
        self.assertEqual(summary.read_date, "2026-09-28")
        self.assertEqual(summary.latest_month, "202610")
        self.assertEqual(summary.bill_count, 3)

    def test_history_keeps_24_latest(self):
        bills = [Bill(f"{2000 + i}01", 1.0, 1.0, 0.0, "", float(i)) for i in range(30)]
        summary = summarize(bills)
        self.assertEqual(len(summary.history), 24)
        self.assertEqual(summary.history[-1]["m"], "202901")

    def test_empty_raises(self):
        with self.assertRaises(ApiError):
            summarize([])
