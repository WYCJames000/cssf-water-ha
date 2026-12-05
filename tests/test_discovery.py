import json
import unittest

from water_cs.api import Summary
from water_cs.discovery import build_messages, offline_messages


def sample_summary():
    return Summary(
        total=438.0,
        last_usage=26.0,
        last_amount=75.66,
        owed=0.0,
        read_date="2026-09-28",
        latest_month="202610",
        bill_count=22,
        history=(
            {"m": "202608", "v": 14.0, "a": 40.74},
            {"m": "202610", "v": 26.0, "a": 75.66},
        ),
    )


class DiscoveryTest(unittest.TestCase):
    def setUp(self):
        self.messages = build_messages(sample_summary())
        self.by_topic = {topic: payload for topic, payload, _ in self.messages}

    def test_message_count(self):
        self.assertEqual(len(self.messages), 12)

    def test_total_sensor(self):
        payload = json.loads(self.by_topic["homeassistant/sensor/water_cs_total/config"])
        self.assertEqual(payload["device_class"], "water")
        self.assertEqual(payload["state_class"], "total_increasing")
        self.assertEqual(payload["unit_of_measurement"], "m³")
        self.assertEqual(payload["availability_topic"], "water_cs/status")

    def test_all_retained(self):
        self.assertTrue(all(retain for _, _, retain in self.messages))

    def test_state_values(self):
        self.assertEqual(self.by_topic["water_cs/total/state"], "438.0")
        self.assertEqual(self.by_topic["water_cs/last_usage/state"], "26.0")
        self.assertEqual(self.by_topic["water_cs/last_amount/state"], "75.66")
        self.assertEqual(self.by_topic["water_cs/owed/state"], "0.00")
        self.assertEqual(self.by_topic["water_cs/read_date/state"], "2026-09-28")
        self.assertEqual(self.by_topic["water_cs/status"], "online")

    def test_total_attributes(self):
        attrs = json.loads(self.by_topic["water_cs/total/attrs"])
        self.assertEqual(attrs["last_month"], "202610")
        self.assertEqual(attrs["bill_count"], 22)
        self.assertEqual(len(attrs["history"]), 2)

    def test_offline(self):
        self.assertEqual(offline_messages(), [("water_cs/status", "offline", True)])
