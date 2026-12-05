"""江苏中法水务账单接口客户端与数据汇总。

接口是微信「微营业厅」页面使用的非公开接口，可能随时变更。
本项目不内置任何凭据，auth/meter/openid 均由使用者自行配置。
"""

from __future__ import annotations

import http.client
import json
import re
import urllib.parse
from dataclasses import dataclass
from datetime import date
from typing import Any

from .config import Config

HOST = "www.cssf.cc"
BILL_PATH = "/WaterOracle/waterweb/v1/PersonBill/ChaXunShuiFeiNew"
REFERER = "https://www.cssf.cc/WeiXinNew/Page/BillList.aspx"
_DATE_RE = re.compile(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})")


class ApiError(RuntimeError):
    """接口返回空响应、结构异常或数据不可用。"""


@dataclass(frozen=True)
class Bill:
    """一期抄表账单。"""

    month: str          # RECMONTH，例如 202610
    usage: float        # WATERUSE，本期用水量 m3
    amount: float       # ZJE，本期水费
    owed: float         # QFJE，欠费
    read_date: str      # READ_DATE，归一化为 YYYY-MM-DD；无法解析时为空串
    reading: float      # REC_CURRCODE，最新表读数（累计）


@dataclass(frozen=True)
class Summary:
    """发布到 Home Assistant 的汇总数据。"""

    total: float
    last_usage: float
    last_amount: float
    owed: float
    read_date: str
    latest_month: str
    bill_count: int
    history: tuple[dict[str, Any], ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "last_usage": self.last_usage,
            "last_amount": self.last_amount,
            "owed": self.owed,
            "read_date": self.read_date,
            "latest_month": self.latest_month,
            "bill_count": self.bill_count,
            "history": list(self.history),
        }


def _number(value: Any, field: str, month: str) -> float:
    if value is None or value == "":
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ApiError(f"账单 {month} 的 {field} 不是数字：{value!r}") from exc


def _normalise_date(value: str) -> str:
    match = _DATE_RE.search(value or "")
    if not match:
        return ""
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3))).isoformat()
    except ValueError:
        return ""


def parse_bills(raw: str) -> list[Bill]:
    """解析接口响应，按账期升序返回。

    接口可能返回 JSON 数组，也可能把数组再编码成 JSON 字符串（双重编码）。
    """

    text = raw.strip()
    if not text:
        raise ApiError("接口返回空响应（auth 可能已失效）")

    try:
        data: Any = json.loads(text)
        if isinstance(data, str):
            data = json.loads(data)
    except json.JSONDecodeError as exc:
        raise ApiError(f"响应不是合法 JSON：{text[:120]}") from exc

    if not isinstance(data, list):
        raise ApiError(f"响应结构异常（期望数组）：{text[:120]}")

    bills: list[Bill] = []
    for item in data:
        if not isinstance(item, dict) or not item.get("RECMONTH"):
            continue
        month = str(item["RECMONTH"])
        bills.append(
            Bill(
                month=month,
                usage=_number(item.get("WATERUSE"), "WATERUSE", month),
                amount=_number(item.get("ZJE"), "ZJE", month),
                owed=_number(item.get("QFJE"), "QFJE", month),
                read_date=_normalise_date(str(item.get("READ_DATE") or "")),
                reading=_number(item.get("REC_CURRCODE"), "REC_CURRCODE", month),
            )
        )

    if not bills:
        raise ApiError("响应中没有有效账单")
    bills.sort(key=lambda bill: bill.month)
    return bills


def summarize(bills: list[Bill]) -> Summary:
    """取最新一期作为当前值，并保留最近 24 期历史。"""

    if not bills:
        raise ApiError("没有可汇总的账单")
    ordered = sorted(bills, key=lambda bill: bill.month)
    latest = ordered[-1]
    return Summary(
        total=latest.reading,
        last_usage=latest.usage,
        last_amount=latest.amount,
        owed=sum(bill.owed for bill in ordered),
        read_date=latest.read_date,
        latest_month=latest.month,
        bill_count=len(ordered),
        history=tuple(
            {"m": bill.month, "v": bill.usage, "a": bill.amount}
            for bill in ordered[-24:]
        ),
    )


def fetch_bills(config: Config) -> list[Bill]:
    """从账单接口取数并解析。

    关键点：服务端按小写 auth 精确匹配请求头。urllib 会把头名
    首字母大写（Auth），因此这里必须使用 http.client 手工发送头。
    """

    end_month = config.end_month or f"{date.today().year + 1}12"
    query = urllib.parse.urlencode(
        {
            "meter": config.meter,
            "leiXing": "1",
            "SnianYue": config.start_month,
            "EnianYue": end_month,
            "openid": config.openid,
        }
    )

    conn = http.client.HTTPSConnection(HOST, timeout=25)
    try:
        conn.putrequest("GET", f"{BILL_PATH}?{query}", skip_accept_encoding=True)
        for name, value in (
            ("auth", config.auth),
            ("User-Agent", config.user_agent),
            ("X-Requested-With", "XMLHttpRequest"),
            ("Accept", "application/json, text/javascript, */*; q=0.01"),
            ("Referer", REFERER),
        ):
            conn.putheader(name, value)
        conn.endheaders()
        response = conn.getresponse()
        raw = response.read().decode("utf-8", "replace")
        status = response.status
    finally:
        conn.close()

    if status != 200:
        raise ApiError(f"HTTP {status}：{raw[:120]}")
    return parse_bills(raw)
