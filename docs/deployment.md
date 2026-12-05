# 部署指南

本文以 Linux + systemd 用户级服务为例。NAS、树莓派、迷你主机均可照做。

## 1. 准备 MQTT Broker

如果 Home Assistant 已经配置好 MQTT 集成，可直接复用现有 Broker。否则先安装 Mosquitto：

`@bash
sudo apt install mosquitto mosquitto-clients
sudo systemctl enable --now mosquitto
`@

在 HA 中进入 **设置 → 设备与服务 → 添加集成 → MQTT**，填入 Broker 地址与账号。

创建本项目专用账号（可选，但推荐）：

`@bash
sudo mosquitto_passwd -c /etc/mosquitto/passwd water-cs
sudo systemctl restart mosquitto
`@

## 2. 安装项目

`@bash
git clone https://github.com/WYCJames000/cssf-water-ha.git ~/cssf-water-ha
cd ~/cssf-water-ha
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
cp config.example.json config.json
chmod 600 config.json
`@

编辑 `config.json`，填入 `auth`、`meter`、`openid`、`user_agent` 和 MQTT 信息。

## 3. 先手动跑一次

`@bash
water-cs --config config.json --dry-run   # 只取数
water-cs --config config.json             # 取数并发布
`@

确认 HA 中出现「江苏中法水务」设备，且数字与微信页面一致。

## 4. 安装 systemd 单元

`@bash
mkdir -p ~/.config/systemd/user
cp deploy/water-cs.service deploy/water-cs.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now water-cs.timer
loginctl enable-linger "$USER"
`@

检查 `deploy/water-cs.service` 中的路径是否与你的安装目录一致。若使用系统级 systemd，
请把 `%h` 换成绝对路径，并添加 `User=`。

## 5. 验证

`@bash
systemctl --user list-timers water-cs.timer
systemctl --user start water-cs.service
journalctl --user -u water-cs.service -n 50 --no-pager
tail -n 20 logs/poll.log
`@

也可在 Broker 侧确认消息：

`@bash
mosquitto_sub -h 127.0.0.1 -t 'water_cs/#' -v
mosquitto_sub -h 127.0.0.1 -t 'homeassistant/sensor/water_cs_+/config' -v
`@

## 6. 升级

`@bash
cd ~/cssf-water-ha
git pull
. .venv/bin/activate
python -m pip install -e .
`@

定时器是 `oneshot`，下一次触发会自动使用新代码，无需重启。

## 7. 卸载

`@bash
systemctl --user disable --now water-cs.timer
rm ~/.config/systemd/user/water-cs.{service,timer}
systemctl --user daemon-reload
`@

HA 中的实体可以使用 MQTT 集成删除，或发布空配置到对应 discovery topic 清理。

## 常见部署问题

| 问题 | 处理 |
| --- | --- |
| `water-cs: command not found` | 未激活 venv，或用绝对路径 `.venv/bin/water-cs` |
| systemd 启动失败 | `journalctl --user -u water-cs.service` 查看；多半是路径或权限 |
| 用户退出后不运行 | 执行 `loginctl enable-linger "$USER"` |
| 实体一直 unavailable | 检查 `water_cs/status` 是否为 online，以及 HA 的 MQTT 连接 |
| Broker 拒绝连接 | 核对端口、用户名、密码；必要时看 Mosquitto 日志 |
