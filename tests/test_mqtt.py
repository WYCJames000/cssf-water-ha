import unittest

from water_cs.mqtt import connect_packet, encode_remaining_length, publish_packet


def body_of(packet):
    index = 1
    while packet[index] & 0x80:
        index += 1
    return packet[index + 1:]


class RemainingLengthTest(unittest.TestCase):
    def test_single_byte(self):
        self.assertEqual(encode_remaining_length(0), b"\x00")
        self.assertEqual(encode_remaining_length(127), b"\x7f")

    def test_two_bytes(self):
        self.assertEqual(encode_remaining_length(128), b"\x80\x01")
        self.assertEqual(encode_remaining_length(16383), b"\xff\x7f")

    def test_three_bytes(self):
        self.assertEqual(encode_remaining_length(16384), b"\x80\x80\x01")

    def test_negative(self):
        with self.assertRaises(ValueError):
            encode_remaining_length(-1)


class ConnectPacketTest(unittest.TestCase):
    def test_header_and_protocol(self):
        packet = connect_packet(b"water-cs-test")
        self.assertEqual(packet[0], 0x10)
        body = body_of(packet)
        self.assertEqual(body[:6], b"\x00\x04MQTT")
        self.assertEqual(body[6], 4)
        self.assertEqual(body[7], 0x02)
        self.assertEqual(body[8:10], b"\x00\x3c")

    def test_credentials_flags(self):
        body = body_of(connect_packet(b"c", "user", "pass"))
        self.assertEqual(body[7], 0xC2)

    def test_username_only(self):
        body = body_of(connect_packet(b"c", "user"))
        self.assertEqual(body[7], 0x82)


class PublishPacketTest(unittest.TestCase):
    def test_qos0_retain(self):
        self.assertEqual(publish_packet("water_cs/status", "online", True)[0], 0x31)

    def test_non_retain(self):
        self.assertEqual(publish_packet("a/b", "x")[0], 0x30)
