# Changelog

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 与
[语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

## [1.0.0] - 2026-12-05

### Added

- 从江苏中法水务微信「微营业厅」账单接口拉取用水记录。
- 纯标准库实现的 MQTT 3.1.1 发布器，无第三方依赖。
- Home Assistant MQTT 自动发现：累计用水、本期用水、本期水费、欠费、最近抄表。
- `--dry-run` 取数自检、失败时发布 `offline` 可用性状态。
- systemd 用户级 service/timer 示例（每日 06:23）。
- 离线单元测试与 GitHub Actions CI。

[Unreleased]: https://github.com/WYCJames000/cssf-water-ha/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/WYCJames000/cssf-water-ha/releases/tag/v1.0.0
