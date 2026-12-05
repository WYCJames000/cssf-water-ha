import socket
import threading
import unittest

from water_cs.config import MqttConfig
from water_cs.mqtt import MqttError, publish


class FakeBroker(threading.Thread):
    """只实现 CONNECT -> CONNACK -> 收包 -> DISCONNECT 的假 Broker。"""

    def __init__(self):
        super().__init__(daemon=True)
        self.listener = socket.socket()
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen(1)
        self.port = self.listener.getsockname()[1]
        self.received = bytearray()
        self.finished = threading.Event()

    def run(self):
        try:
            conn, _ = self.listener.accept()
            with conn:
                conn.settimeout(3)
                conn.sendall(b"\x20\x02\x00\x00")
                while True:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    self.received.extend(chunk)
                    if b"\xe0\x00" in chunk:
                        break
        except OSError:
            pass
        finally:
            self.finished.set()

    def close(self):
        self.listener.close()


class PublishTest(unittest.TestCase):
    def test_publish_sends_and_disconnects(self):
        broker = FakeBroker()
        broker.start()
        try:
            publish(
                MqttConfig(host="127.0.0.1", port=broker.port),
                [
                    ("water_cs/status", "online", True),
                    ("water_cs/total/state", "438.0", True),
                ],
            )
            self.assertTrue(broker.finished.wait(3))
        finally:
            broker.close()
        payload = bytes(broker.received)
        self.assertIn(b"water_cs/status", payload)
        self.assertIn(b"online", payload)
        self.assertIn(b"water_cs/total/state", payload)
        self.assertTrue(payload.endswith(b"\xe0\x00"))

    def test_connection_refused(self):
        probe = socket.socket()
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()
        with self.assertRaises(MqttError):
            publish(MqttConfig(host="127.0.0.1", port=port), [])
