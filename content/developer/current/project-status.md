---
title: "如何阅读双端项目状态"
description: "用证据边界判断 Android 与 Web 的构建、运行、终局和发布结论"
tags:
  - 工程决策
  - 状态判断
  - Android
  - Web
aliases:
  - "/current/project-status"
---

游戏能继续推进，不代表能在预定时间内通关；候选 APK 可以下载，也不代表它已经具备稳定版资格。判断项目状态时，先确认测试的是哪个版本、从哪里开始，以及实际完成了什么。

**状态核对日期：2026 年 11 月 29 日。**

## 当前双端状态

| 对象 | 已有证据 | 尚不能确认 |
| --- | --- | --- |
| Android 预发布版 | 已公开发布 MOD 1.0.3；发布说明记录受保护的完整构建、独立验签和 API 37 覆盖安装 | 完整挑战、终局、存档往返及真实新档节奏 |
| Android 后续开发版 | 发布说明记载继承存档完成 EC1–EC12 各 5 次真实结算及首次现实重置 | 修复是否已进入公开 APK；新档能否按时通关 |
| Web 当前节奏测试 | 本轮交接记录显示 7× 跑次首次现实用时 73 分 34 秒，最后有效采样为 174 分 05 秒，尚未通关 | 最终存档未导出，原始采样尚未独立核验 |
| Web 历史新档测试 | 旧版曾记录终局字段 `isGameEnd=true`，耗时 10451.1 秒 | 不能替代当前源码、速度模式或 Android 的验收 |

双端本轮的节奏结论均为 **PACING FAIL**。Android 已公开的预发布 APK 与后续开发候选必须分开看待；Web 的历史通关也不能抵消当前跑次的节奏失败。

Android 的公开证据见 [MOD 1.0.3 预发布说明](https://github.com/OrekiDawson/AD-Oreki-Edition-Android/releases/tag/android-prerelease-3.21.0-32e5553f)。Web 本轮数字来自开发交接记录，属于待原始证据复核的测试结果，不代表线上版本的确定表现。历史 Web 终局记录可按源码定位查阅：OrekiDawson/AD-Oreki-Edition-Web，Commit `f7044da0f80a50ccbe5cd827fea717b4d5a1eae6`，路径 `reports/R104/web/r121-01/README.md`。

## 为什么首次现实并不是通关

首次现实是前半程的重要检查点。目标是约 75 分钟进入现实，随后在约 180 分钟完成终局。这个时间表是体验目标，不是到点强制解锁。即使第一次现实符合目标，如果后续资源积累、自动化或挑战循环长期停滞，整体仍然不合格。

Android 的继承档测试适合定位永恒挑战和现实重置问题，却无法衡量从新档开始的完整耗时。Web 的新档测试应单独记录现实前后的实际墙钟时间，避免用游戏内加速时间代替真实体验。

双端正在讨论统一阶段速度与手动倍率，详见 [Android #332](https://github.com/OrekiDawson/AD-Oreki-Edition-Android/issues/332) 和 [Web #158](https://github.com/OrekiDawson/AD-Oreki-Edition-Web/issues/158)。这些是尚未完成验收的开发目标，不是当前公开版本的已实现功能。

## 如何判断一个修复能否交付

先确认源码版本与产物哈希，再验证安装、实际结算和重置后的状态。最后使用全新存档记录各阶段的真实耗时及终局字段。源码检查、构建、设备安装、真实运行、节奏与渠道发布是独立结论；任意一项成功都不能替代其他项目。

若两个平台的存档起点、速度模式或测试版本不同，不能仅凭里程碑时间认定某一端更快。双端的实现可以不同，但资源、结算、阶段判据和玩家可见行为应遵守共同规则。

## 相关条目

[发布资格](/developer/current/release-status) · [双端行为一致性](/developer/architecture/parity) · [Android 自动化停滞的排查方法](/developer/current/known-issues) · [运行证据索引](/developer/evidence/)
