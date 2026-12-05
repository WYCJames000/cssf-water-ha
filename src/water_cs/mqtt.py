"""最小 MQTT 3.1.1 发布器（QoS 0，仅标准库）。"""

from __future__ import annotations

import os
import socket
import struct
import time
from collections.abc import Iterable

from .config import MqttConfig


class MqttError(RuntimeError):
    """连接或发布失败。"""


def encode_remaining_length(value: int) -> bytes:
    """MQTT 可变长度编码。"""

    if value < 0:
        raise ValueError("remaining length 必须 >= 0")
    out = bytearray()
    while True:
        digit = value % 128
        value //= 128
        if value:
            digit |= 0x80
        out.append(digit)
        if not value:
            return bytes(out)


def encode_string(value: str | bytes) -> bytes:
    raw = value.encode("utf-8") if isinstance(value, str) else value
    if len(raw) > 0xFFFF:
        raise ValueError("MQTT 字符串超过 65535 字节")
    return struct.pack("!H", len(raw)) + raw


def connect_packet(
    client_id: bytes,
    username: str = "",
    password: str = "",
    keepalive: int = 60,
) -> bytes:
    """构造 CONNECT 报文（clean session）。"""

    flags = 0x02
    extra = b""
    if username:
        flags |= 0x80
        extra += encode_string(username)
        if password:
            flags |= 0x40
            extra += encode_string(password)

    variable = (
        encode_string(b"MQTT")
        + bytes([4, flags, 0, keepalive])
        + encode_string(client_id)
        + extra
    )
    return bytes([0x10]) + encode_remaining_length(len(variable)) + variable


def publish_packet(topic: str, payload: str | bytes, retain: bool = False) -> bytes:
    """构造 PUBLISH 报文（QoS 0）。"""

    body = encode_string(topic) + (
        payload.encode("utf-8") if isinstance(payload, str) else payload
    )
    header = 0x30 | (1 if retain else 0)
    return bytes([header]) + encode_remaining_length(len(body)) + body


def _recv_exact(sock: socket.socket, size: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < size:
        chunk = sock.recv(size - len(chunks))
        if not chunk:
            raise MqttError("MQTT 连接被对端关闭")
        chunks.extend(chunk)
    return bytes(chunks)


def publish(
    config: MqttConfig,
    messages: Iterable[tuple[str, str, bool]],
) -> None:
    """连接 Broker，依次发布 (topic, payload, retain)，然后断开。"""

    client_id = config.client_id_prefix.encode("utf-8") + b"-" + os.urandom(4).hex().encode()
    try:
        sock = socket.create_connection((config.host, int(config.port)), timeout=15)
    except OSError as exc:
        raise MqttError(f"无法连接 MQTT Broker {config.host}:{config.port}：{exc}") from exc

    try:
        sock.sendall(connect_packet(client_id, config.username, config.password))
        connack = _recv_exact(sock, 4)
        if connack[0] != 0x20:
            raise MqttError("MQTT CONNACK 报文异常")
        if connack[3] != 0:
            raise MqttError(f"MQTT 连接被拒绝（返回码 {connack[3]}）")

        for topic, payload, retain in messages:
            sock.sendall(publish_packet(topic, payload, retain))
        sock.sendall(b"\xe0\x00")  # DISCONNECT
        time.sleep(0.2)
    except OSError as exc:
        raise MqttError(f"MQTT 发布失败：{exc}") from exc
    finally:
        sock.close()
