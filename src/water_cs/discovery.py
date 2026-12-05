"""Home Assistant MQTT Discovery 载荷。"""

from __future__ import annotations

import json

from .api import Summary

BASE_TOPIC = "water_cs"
STATUS_TOPIC = f"{BASE_TOPIC}/status"
DISCOVERY_PREFIX = "homeassistant"


def build_messages(summary: Summary) -> list[tuple[str, str, bool]]:
    """生成 5 个传感器配置、可用性状态与状态值。"""

    device = {
        "identifiers": ["water_cs"],
        "name": "江苏中法水务",
        "manufacturer": "江苏中法水务",
        "model": "微信营业厅",
    }
    base = {
        "device": device,
        "availability_topic": STATUS_TOPIC,
        "payload_available": "online",
        "payload_not_available": "offline",
    }
    sensors = [
        dict(
            base,
            name="累计用水",
            unique_id="water_cs_total",
            state_topic=f"{BASE_TOPIC}/total/state",
            unit_of_measurement="m³",
            device_class="water",
            state_class="total_increasing",
            json_attributes_topic=f"{BASE_TOPIC}/total/attrs",
            icon="mdi:water",
        ),
        dict(
            base,
            name="本期用水",
            unique_id="water_cs_last_usage",
            state_topic=f"{BASE_TOPIC}/last_usage/state",
            unit_of_measurement="m³",
            device_class="water",
            icon="mdi:water-outline",
        ),
        dict(
            base,
            name="本期水费",
            unique_id="water_cs_last_amount",
            state_topic=f"{BASE_TOPIC}/last_amount/state",
            unit_of_measurement="CNY",
            device_class="monetary",
            icon="mdi:cash",
        ),
        dict(
            base,
            name="欠费",
            unique_id="water_cs_owed",
            state_topic=f"{BASE_TOPIC}/owed/state",
            unit_of_measurement="CNY",
            device_class="monetary",
            icon="mdi:cash-alert",
        ),
        dict(
            base,
            name="最近抄表",
            unique_id="water_cs_read_date",
            state_topic=f"{BASE_TOPIC}/read_date/state",
            device_class="date",
            icon="mdi:calendar-check",
        ),
    ]

    messages: list[tuple[str, str, bool]] = [
        (
            f"{DISCOVERY_PREFIX}/sensor/{sensor['unique_id']}/config",
            json.dumps(sensor, ensure_ascii=False),
            True,
        )
        for sensor in sensors
    ]
    messages += [
        (STATUS_TOPIC, "online", True),
        (f"{BASE_TOPIC}/total/state", f"{summary.total:.1f}", True),
        (f"{BASE_TOPIC}/last_usage/state", f"{summary.last_usage:.1f}", True),
        (f"{BASE_TOPIC}/last_amount/state", f"{summary.last_amount:.2f}", True),
        (f"{BASE_TOPIC}/owed/state", f"{summary.owed:.2f}", True),
        (f"{BASE_TOPIC}/read_date/state", summary.read_date or "unknown", True),
        (
            f"{BASE_TOPIC}/total/attrs",
            json.dumps(
                {
                    "last_month": summary.latest_month,
                    "last_usage": summary.last_usage,
                    "last_amount": summary.last_amount,
                    "bill_count": summary.bill_count,
                    "history": list(summary.history),
                },
                ensure_ascii=False,
            ),
            True,
        ),
    ]
    return messages


def offline_messages() -> list[tuple[str, str, bool]]:
    return [(STATUS_TOPIC, "offline", True)]
