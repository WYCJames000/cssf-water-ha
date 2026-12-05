"""轮转日志：单文件超过 1 MB 后改名为 poll.log.1。"""

from __future__ import annotations

import os
import time
from pathlib import Path

MAX_BYTES = 1_000_000


def log(message: str, path: str | os.PathLike[str] | None = None) -> None:
    log_path = Path(path or os.environ.get("WATER_CS_LOG", "logs/poll.log"))
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + message
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        if log_path.exists() and log_path.stat().st_size > MAX_BYTES:
            os.replace(log_path, log_path.with_name(log_path.name + ".1"))
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    except OSError:
        pass
    print(line)
