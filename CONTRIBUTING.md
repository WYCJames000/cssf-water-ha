# 贡献指南

感谢你愿意改进这个项目。请先阅读以下约定。

## 提交 issue

- 说明操作系统、Python 版本、Home Assistant 版本。
- 附上**脱敏后**的日志与错误信息。
- 不要粘贴 `auth`、`openid`、`meter`、完整 HAR 或账单截图。

## 提交 pull request

1. Fork 并创建分支。
2. 保持改动聚焦，避免无关的重排与格式化。
3. 新增行为需要附带离线测试（不访问真实接口、不连接真实 MQTT）。
4. 本地运行：

`@bash
python -m pip install -e .
python -m unittest discover -s tests -v
python -m compileall -q src
`@

5. 在 PR 描述中说明改动动机、行为变化与验证方式。

## 代码风格

- 仅使用 Python 标准库，除非有充分理由。
- 面向用户的日志与错误信息使用中文，代码标识符使用英文。
- 新增配置项必须更新 `config.example.json`、README 配置表和 `docs/deployment.md`。

## 提交信息

使用简短的祈使句，例如：

`@text
Add retry for transient MQTT failures
Fix date normalisation for single-digit months
`@
