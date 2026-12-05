# 设计说明

## 目标

把一项高频但低频变动的家庭数据（水费/用水量）稳定地放进 Home Assistant，
同时让部署和排障成本尽可能低。

## 非目标

- 不做实时水流量监测（水表本身是双月抄表）。
- 不做多账户、多水表管理。
- 不自动登录微信、不绕过验证码、不自动续期凭据。
- 不引入数据库、消息队列之外的基础设施。

## 关键取舍

### 纯标准库，而不是 requests + paho-mqtt

取数是一个 GET，MQTT 只需要 CONNECT + PUBLISH + DISCONNECT。用标准库可以把依赖降为零，
在 NAS、容器、旧 Python 环境里都不会因为缺包而启动失败。代价是 MQTT 只支持 QoS 0，
但这正是 MQTT Discovery 的常用模式。

### MQTT Discovery，而不是自定义集成

自定义集成需要维护 `manifest.json`、config flow、版本兼容，升级 HA 时容易坏。
MQTT Discovery 由 HA 原生支持，实体自动出现，代码只负责发布 retained 消息。

### 每天一次，而不是每 6 小时

账单按双月更新，提高频率没有信息增益，反而增加被限流的风险。每天 06:23 一次，
配合 0–300 秒随机延迟，足够及时。

### 失败时发布 offline，而不是静默退出

`water_cs/status` 是 5 个实体的 `availability_topic`。取数失败时发布 `offline`，
HA 会把实体标为不可用，用户能立刻看到问题；成功时恢复 `online`。

### 日志轮转自己实现

单文件超过 1 MB 改名为 `poll.log.1`，避免在 NAS 上无限增长。没有引入 logging 配置，
是因为只有一个输出目标，简单函数更直观。

## 数据流

`@text
config.json ──> fetch_bills() ──> parse_bills() ──> summarize()
                                                      │
                                                      ├─> build_messages()
                                                      │       │
                                                      │       └─> MQTT publish (retained)
                                                      │
                                                      └─> log()
`@

## 可测试性

网络与 MQTT 都被隔离在 `fetch_bills()` / `publish()` 中，解析、汇总、Discovery 载荷
都是纯函数，可以用本地样例账单离线测试。CI 在 Python 3.10/3.11/3.12 上运行同一套测试。
