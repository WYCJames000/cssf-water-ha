"""配置加载与校验。"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    """配置文件缺失或字段不合法。"""


@dataclass(frozen=True)
class MqttConfig:
    """MQTT Broker 连接参数。"""

    host: str
    port: int = 1883
    username: str = ""
    password: str = ""
    client_id_prefix: str = "water-cs"


@dataclass(frozen=True)
class Config:
    """运行配置。mqtt 为 None 时只允许 --dry-run。"""

    auth: str
    meter: str
    openid: str
    user_agent: str
    start_month: str = "201901"
    end_month: str = ""
    mqtt: MqttConfig | None = None


def _require(data: dict[str, Any], key: str, section: str = "") -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        prefix = f"{section}." if section else ""
        raise ConfigError(f"缺少必填配置项：{prefix}{key}")
    return value.strip()


def load_config(path: str | os.PathLike[str] | None = None) -> Config:
    """读取并校验 JSON 配置。

    默认读取当前目录的 config.json，可用 WATER_CS_CONFIG 环境变量覆盖。
    """

    if path is None:
        path = os.environ.get("WATER_CS_CONFIG", "config.json")
    config_path = Path(path)
    if not config_path.is_file():
        raise ConfigError(f"配置文件不存在：{config_path}")

    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"配置文件不是合法 JSON：{exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError("配置文件顶层必须是 JSON 对象")

    mqtt: MqttConfig | None = None
    mqtt_raw = raw.get("mqtt")
    if mqtt_raw is not None:
        if not isinstance(mqtt_raw, dict):
            raise ConfigError("mqtt 必须是 JSON 对象")
        try:
            port = int(mqtt_raw.get("port", 1883))
        except (TypeError, ValueError) as exc:
            raise ConfigError("mqtt.port 必须是整数") from exc
        if not 1 <= port <= 65535:
            raise ConfigError("mqtt.port 必须在 1-65535 之间")
        mqtt = MqttConfig(
            host=_require(mqtt_raw, "host", "mqtt"),
            port=port,
            username=str(mqtt_raw.get("username", "")),
            password=str(mqtt_raw.get("password", "")),
            client_id_prefix=str(mqtt_raw.get("client_id_prefix", "water-cs")),
        )

    return Config(
        auth=_require(raw, "auth"),
        meter=_require(raw, "meter"),
        openid=_require(raw, "openid"),
        user_agent=_require(raw, "user_agent"),
        start_month=str(raw.get("start_month", "201901")),
        end_month=str(raw.get("end_month", "")),
        mqtt=mqtt,
    )
