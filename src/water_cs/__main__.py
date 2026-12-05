"""命令行入口：python -m water_cs --config config.json"""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .api import ApiError, fetch_bills, summarize
from .config import Config, ConfigError, load_config
from .discovery import build_messages, offline_messages
from .logging_setup import log
from .mqtt import MqttError, publish


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="water-cs",
        description="江苏中法水务用水数据 -> MQTT -> Home Assistant",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="配置文件路径（默认 config.json，也可用 WATER_CS_CONFIG 指定）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只取数并打印 JSON 摘要，不连接 MQTT",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser.parse_args(argv)


def _publish_offline(config: Config) -> None:
    if config.mqtt is None:
        return
    try:
        publish(config.mqtt, offline_messages())
    except (MqttError, OSError) as exc:
        log(f"offline publish failed: {exc}")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    try:
        config = load_config(args.config)
    except ConfigError as exc:
        log(f"FAIL {type(exc).__name__}: {exc}")
        return 2

    try:
        bills = fetch_bills(config)
        summary = summarize(bills)
    except ApiError as exc:
        log(f"FAIL {type(exc).__name__}: {exc}")
        if not args.dry_run:
            _publish_offline(config)
        return 1

    if args.dry_run:
        print(json.dumps(summary.as_dict(), ensure_ascii=False, indent=2))
        return 0

    if config.mqtt is None:
        log("FAIL ConfigError: 缺少 mqtt 配置（或使用 --dry-run）")
        return 2

    try:
        publish(config.mqtt, build_messages(summary))
    except (MqttError, OSError) as exc:
        log(f"FAIL {type(exc).__name__}: {exc}")
        return 1

    log(
        "ok total=%.1f last=%.1f(%s) amount=%.2f owed=%.2f read=%s bills=%d"
        % (
            summary.total,
            summary.last_usage,
            summary.latest_month,
            summary.last_amount,
            summary.owed,
            summary.read_date,
            summary.bill_count,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
