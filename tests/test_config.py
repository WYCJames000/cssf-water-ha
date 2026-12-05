import json
import os
import tempfile
import unittest
from pathlib import Path

from water_cs.config import ConfigError, load_config

BASE = {
    "auth": "a",
    "meter": "m",
    "openid": "o",
    "user_agent": "ua",
}


class LoadConfigTest(unittest.TestCase):
    def write(self, payload):
        tmp = tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        )
        json.dump(payload, tmp)
        tmp.close()
        self.addCleanup(lambda: Path(tmp.name).unlink(missing_ok=True))
        return tmp.name

    def test_defaults(self):
        config = load_config(self.write(BASE))
        self.assertEqual(config.start_month, "201901")
        self.assertIsNone(config.mqtt)

    def test_mqtt(self):
        payload = dict(
            BASE,
            mqtt={"host": "127.0.0.1", "port": 1883, "username": "u", "password": "p"},
        )
        config = load_config(self.write(payload))
        self.assertEqual(config.mqtt.host, "127.0.0.1")
        self.assertEqual(config.mqtt.port, 1883)

    def test_missing_key(self):
        payload = dict(BASE)
        del payload["auth"]
        with self.assertRaises(ConfigError):
            load_config(self.write(payload))

    def test_bad_port(self):
        payload = dict(BASE, mqtt={"host": "h", "port": "abc"})
        with self.assertRaises(ConfigError):
            load_config(self.write(payload))

    def test_missing_file(self):
        with self.assertRaises(ConfigError):
            load_config("/nonexistent/config.json")

    def test_env_override(self):
        path = self.write(BASE)
        os.environ["WATER_CS_CONFIG"] = path
        self.addCleanup(lambda: os.environ.pop("WATER_CS_CONFIG", None))
        self.assertEqual(load_config().meter, "m")
