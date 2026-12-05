> **AI 生成声明**：本仓库的代码、文档、测试与提交信息由 AI 辅助生成，可能存在错误、遗漏或过时内容。项目仅供个人学习与家庭自动化参考，与江苏中法水务不存在隶属、合作或授权关系。使用前请自行审查代码，并遵守相关服务条款与当地法律法规。
>
> **AI-Generated Content Notice**: The code, documentation, tests and commit messages in this repository were produced with AI assistance and may contain errors or outdated information. This is an unofficial personal project, not affiliated with or endorsed by Jiangsu Sino-French Water. Review the code yourself and comply with the applicable terms of service.

# 江苏中法水务用水数据 → Home Assistant

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Home Assistant](https://img.shields.io/badge/Home%20Assistant-MQTT%20Discovery-41BDF5?logo=homeassistant&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)
[![CI](https://github.com/WYCJames000/cssf-water-ha/actions/workflows/ci.yml/badge.svg)](https://github.com/WYCJames000/cssf-water-ha/actions/workflows/ci.yml)

把江苏中法水务微信「微营业厅」里的用水账单，变成 Home Assistant 里可长期留存的传感器数据：
累计用水、本期用水、本期水费、欠费、最近抄表日期，并附带最近 24 期账单历史。

项目刻意保持**系统最小**：一个纯标准库 Python 脚本 + 一个 MQTT Broker + Home Assistant 自带的
MQTT 集成，不需要自定义集成、浏览器自动化或额外的数据库。

## 特性

- **零第三方依赖**：只用 Python 标准库，联网取数、MQTT 发布、日志轮转都在一个包里。
- **自动发现**：通过 Home Assistant MQTT Discovery 自动创建 5 个实体，无需改 HA 的 YAML。
- **可观测**：取数失败时发布 `water_cs/status = offline`，成功时发布 `online`；日志按 1 MB 轮转。
- **可自检**：`--dry-run` 只取数并打印 JSON 摘要，不连接 MQTT，方便核对手机上的数字。
- **历史留档**：累计用水使用 `total_increasing`，可直接接入 HA 能源面板的水表统计。
- **最小权限**：配置文件仅需读权限，建议 `chmod 600`；仓库不包含任何真实凭据。

## 工作原理

`@mermaid
flowchart LR
    A["微信「微营业厅」账单页"] -->|"HTTPS GET + auth 请求头"| B["water-cs 轮询器"]
    B -->|"MQTT Discovery / 状态"| C["MQTT Broker"]
    C --> D["Home Assistant"]
    B -->|"logs/poll.log"| E["本地日志"]
`@

1. 从微信账单页的请求中取得三样配置：`auth`（JWT 请求头）、`meter`（水表号）、`openid`（微信标识）。
2. 轮询器调用账单接口，取回该水表的全部账单（默认从 2019-01 起）。
3. 以最新一期账单为当前值，汇总欠费与最近 24 期历史。
4. 通过 MQTT 发布 Discovery 配置和状态，HA 自动出现一个「江苏中法水务」设备及 5 个实体。
5. 每天定时运行一次；失败时把可用性置为 `offline`，HA 中实体显示为不可用。

## 快速开始

### 1. 环境要求

- Python 3.10 及以上
- 一个 MQTT Broker（例如 Mosquitto），并已在 Home Assistant 中配置 MQTT 集成
- 能访问 `www.cssf.cc` 的网络

### 2. 获取配置

在微信中打开江苏中法水务「微营业厅」的账单/用水明细页，用抓包工具（如 Reqable、Stream）
导出 HAR，从账单接口请求中取得：

| 配置 | 来源 |
| --- | --- |
| `auth` | 请求头 `auth` 的值（一段 JWT） |
| `meter` | 查询参数 `meter`，即水表号 |
| `openid` | 查询参数 `openid` |
| `user_agent` | 同一请求的 `User-Agent` |

> 请只处理**你自己账号**的数据。HAR 文件包含可访问你账单的凭据，不要上传、不要提交到 Git。

### 3. 安装

`@bash
git clone https://github.com/WYCJames000/cssf-water-ha.git
cd cssf-water-ha
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
cp config.example.json config.json
chmod 600 config.json
`@

编辑 `config.json`，填入上一步取得的值和 MQTT 连接信息。

### 4. 自检

`@bash
water-cs --config config.json --dry-run
`@

应输出类似：

`@json
{
  "total": 438.0,
  "last_usage": 26.0,
  "last_amount": 75.66,
  "owed": 0.0,
  "read_date": "2026-09-28",
  "latest_month": "202610",
  "bill_count": 22,
  "history": [ ... ]
}
`@

把 `total`、`last_usage` 与微信页面上的数字对一遍，确认口径一致。

### 5. 首次发布

`@bash
water-cs --config config.json
`@

成功后日志会出现 `ok total=... bills=...`。打开 Home Assistant 的
**设置 → 设备与服务 → MQTT**，应能看到「江苏中法水务」设备。

## Home Assistant 实体

| 实体 | 单位 | device_class | 说明 |
| --- | --- | --- | --- |
| `sensor.water_cs_total`（累计用水） | m³ | water / total_increasing | 最新表读数，可用于能源面板 |
| `sensor.water_cs_last_usage`（本期用水） | m³ | water | 最新一期抄表用量 |
| `sensor.water_cs_last_amount`（本期水费） | CNY | monetary | 最新一期水费 |
| `sensor.water_cs_owed`（欠费） | CNY | monetary | 所有账单欠费合计 |
| `sensor.water_cs_read_date`（最近抄表） | — | date | 最新一期抄表日期 |

累计用水的属性里还带有 `last_month`、`bill_count` 和 `history`（最近 24 期，格式
`{"m": "202610", "v": 26.0, "a": 75.66}`），可用于 ApexCharts 等卡片。

> 注意：`device_class: water` 的传感器不能同时使用 `state_class: measurement`，
> 否则 HA 会在日志中报错。累计量请使用 `total_increasing`。

## 部署为每日定时任务

仓库提供 systemd **用户级**单元示例，见 `deploy/`：

`@bash
mkdir -p ~/.config/systemd/user
cp deploy/water-cs.service deploy/water-cs.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now water-cs.timer
loginctl enable-linger "$USER"   # 未登录时也按时运行
`@

`deploy/water-cs.service` 默认使用仓库内的 `.venv` 和 `config.json`；
如果你的路径不同，请先修改 `ExecStart` 与 `WorkingDirectory`。

查看状态：

`@bash
systemctl --user list-timers water-cs.timer
journalctl --user -u water-cs.service -n 50 --no-pager
tail -f logs/poll.log
`@

定时器默认每天 **06:23** 运行，并带 0–300 秒随机延迟，避免固定时刻集中请求。

## 配置项

| 字段 | 必填 | 默认 | 说明 |
| --- | --- | --- | --- |
| `auth` | 是 | — | 账单请求头中的 JWT |
| `meter` | 是 | — | 水表号 |
| `openid` | 是 | — | 微信 openid |
| `user_agent` | 是 | — | 微信内置浏览器的 User-Agent |
| `start_month` | 否 | `201901` | 历史起始账期，格式 YYYYMM |
| `end_month` | 否 | 明年 12 月 | 历史结束账期，留空自动取明年 |
| `mqtt.host` | 发布时是 | — | Broker 地址 |
| `mqtt.port` | 否 | `1883` | Broker 端口 |
| `mqtt.username` | 否 | 空 | Broker 用户名 |
| `mqtt.password` | 否 | 空 | Broker 密码 |
| `mqtt.client_id_prefix` | 否 | `water-cs` | 客户端 ID 前缀 |

也可以用环境变量 `WATER_CS_CONFIG` 指定配置文件路径，或用 `--config` 覆盖。

## 故障排查

| 现象 | 可能原因 | 处理 |
| --- | --- | --- |
| HTTP 401 或 `{"Success":"false","ErrorCode":401}` | auth 过期；或请求头被写成 `Auth` | 重新抓取 auth；本项目已固定使用小写 `auth` |
| 接口返回空响应 | auth 失效或账号无权访问该表 | 重新在微信打开账单页并抓包 |
| 响应不是合法 JSON | 接口变更，或返回了登录/维护页 HTML | 打开 issue 并附脱敏后的响应片段 |
| MQTT 返回码 4 / 5 | 用户名或密码错误 | 核对 `mqtt.username` / `mqtt.password` |
| HA 中没有实体 | Discovery 未送达或前缀不一致 | `mosquitto_sub -t 'homeassistant/sensor/water_cs_+/config' -v` 检查 |
| 实体显示不可用 | 轮询失败，状态被置为 offline | 查看 `logs/poll.log` 与 `journalctl` |
| 数字与微信不一致 | 账单口径/账期不同 | 用 `--dry-run` 对照 `latest_month` 与页面账期 |

更细的接口观察记录见 `docs/api-notes.md`，部署步骤见 `docs/deployment.md`。

## 安全与隐私

- `config.json` 含可访问账单的凭据，已加入 `.gitignore`，请保持 `600` 权限。
- 仓库、issue、截图、日志中都不要出现 `auth`、`openid`、`meter` 或完整 HAR。
- 日志只记录用量、金额、账期和错误类型，不记录 token。
- 本项目不会自动登录微信、不会自动续期 token；token 失效后需要你重新抓取一次。
- 请控制请求频率（默认每天一次），不要用于批量查询他人账户或压力测试。

## 已知限制

- 接口是微信页面使用的**非公开接口**，没有官方文档与稳定性承诺，可能随时变更或失效。
- 水表为双月抄表，账单只在抄表后更新；「本期用水」不是实时流量。
- 仅支持单个水表；多表需要复制配置或改造代码。
- 累计用水来自最新表读数，历史回填范围受 `start_month` 限制。
- 不含自动告警；如需失败通知，可在定时任务外自行接通知渠道。

## 目录结构

`@text
cssf-water-ha/
├── src/water_cs/          # 采集器（配置、接口、MQTT、发现、CLI）
├── tests/                 # 离线单元测试与样例账单
├── deploy/                # systemd service / timer 示例
├── docs/                  # 接口观察、部署、设计说明
├── config.example.json    # 配置模板（不含真实凭据）
├── pyproject.toml
└── .github/workflows/ci.yml
`@

## 开发与测试

`@bash
python -m pip install -e .
python -m unittest discover -s tests -v
python -m compileall -q src
`@

测试不访问真实接口，也不连接 MQTT，全部使用本地样例数据。

## 免责声明

本项目为个人自用的非官方工具，与江苏中法水务无任何关联。作者不对数据准确性、
服务可用性或因使用本项目造成的任何损失负责。请遵守服务提供方的条款，合理控制请求频率。
如果你不是水表账户持有人，请勿使用本项目查询他人数据。

## License

[MIT](LICENSE)
