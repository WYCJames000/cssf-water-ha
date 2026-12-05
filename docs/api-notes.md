# 接口观察记录

> 本文记录的是对微信「微营业厅」页面所用接口的观察，仅用于说明本项目的取数逻辑。
> 接口没有公开文档，可能随时变化。文中不含任何真实凭据、表号或 openid。

## 请求

`@http
GET https://www.cssf.cc/WaterOracle/waterweb/v1/PersonBill/ChaXunShuiFeiNew
    ?meter=<水表号>
    &leiXing=1
    &SnianYue=<起始账期 YYYYMM>
    &EnianYue=<结束账期 YYYYMM>
    &openid=<微信 openid>

auth: <微信账单页下发的 JWT>
User-Agent: <微信内置浏览器 UA>
X-Requested-With: XMLHttpRequest
Accept: application/json, text/javascript, */*; q=0.01
Referer: https://www.cssf.cc/WeiXinNew/Page/BillList.aspx
`@

## 两个关键坑

### 1. 请求头名必须是小写 `auth`

服务端按小写 `auth` 精确匹配请求头。Python 的 `urllib.request` 会把头名规范成
`Auth`，结果返回 HTTP 200 但内容是：

`@json
{"Success":"false","ErrorCode":401}
`@

本项目使用 `http.client` 的 `putrequest` / `putheader` 手工发送，保留小写头名。
如果你用其他语言或库重写，请先确认实际发出的头名没有被规范化。

### 2. 响应可能是双重编码的 JSON

有时响应是 JSON 数组：

`@json
[{"RECMONTH": "202610", "WATERUSE": "26", ...}]
`@

有时整个数组被再编码成一个 JSON 字符串。解析时需要：

`@python
data = json.loads(text)
if isinstance(data, str):
    data = json.loads(data)
`@

## 字段

| 字段 | 含义 | 本项目用法 |
| --- | --- | --- |
| `RECMONTH` | 账期，YYYYMM | 排序、展示、历史 key |
| `REC_LASTCODE` | 上期表读数 | 仅用于核对 |
| `REC_CURRCODE` | 本期表读数（累计） | 累计用水实体 |
| `WATERUSE` | 本期用水量 m³ | 本期用水实体 |
| `ZJE` | 本期水费 | 本期水费实体 |
| `QFJE` | 欠费金额 | 欠费实体（全部账期求和） |
| `READ_DATE` | 抄表日期 | 归一化为 YYYY-MM-DD |

## 数据口径

- 水表为双月抄表，因此账单通常每两个月一期。
- `READ_DATE` 是实际抄表日，可能早于 `RECMONTH` 所代表的账期。
- 累计用水取最新一期的 `REC_CURRCODE`，不是所有 `WATERUSE` 之和的近似值。
- 欠费为所有返回账期的 `QFJE` 之和；若账户无欠费，结果为 0。

## 凭据与有效期

`auth` 是微信账单页请求头中的 JWT，由服务端签发。它可能过期，过期后表现为空响应、
401 或登录页 HTML。本项目不包含任何可用凭据，也不实现自动登录或自动续期；使用者需要
从自己的微信会话中取得并定期更新。

## 请求频率

上游没有公开的频率限制说明。本项目默认每天请求一次，属于低频个人使用。请勿提高频率、
并发请求或用于批量查询。
