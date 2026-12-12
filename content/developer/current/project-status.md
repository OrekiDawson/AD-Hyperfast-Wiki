---
title: "真实新档长跑"
description: "用真实墙钟、五阶段节奏、终局与存档证据理解平台长跑"
tags:
  - 工程决策
  - 状态判断
  - Android
  - Web
aliases:
  - "/current/project-status"
---

一趟反物质维度新档能否在约三小时内通关，取决于每一层成长有没有给玩家留出真正的选择。早些买到一个升级能省几秒，卡在同一个永恒挑战却可能耗掉半小时。长跑解决的是把这些局部变化连成一趟完整旅程的问题。

## 用墙钟观察五段旅程

| 真实时间 | 预期体验 |
| --- | --- |
| 0～30 分钟 | 建立维度生产和最初的成长循环 |
| 30～75 分钟 | 展开无限、永恒与挑战 |
| 75～130 分钟 | 进入现实，探索主要天神 |
| 130～165 分钟 | 推进后期挑战和佩勒 |
| 165～180 分钟 | 完成最终突破及正式终局结算 |

设计目标是真实新档在 180 分钟内合法通关，并尽量接近这一时长。阶段窗口用来发现玩法被压缩或长时间停滞。真正解锁仍取决于资源、挑战和重置条件。首次 Reality 早于 70 分钟会触发节奏失败审查。前半程合适也可能在天神阶段卡住，因此还要观察后续里程碑。

<span id="首次现实后的耗时"></span>

### 旧版 Web 的一次 7× 实测

这次测试在 73 分 34 秒达到首次现实，最后一次有效采样在 174 分 05 秒，仍未通关。首次现实后又运行了 100 分 31 秒，这次测试没有导出最终存档。该结果对应当时的 Web 测试配置。详见[原记录所在版本](https://github.com/OrekiDawson/AD-Hyperfast-Wiki/tree/b74b8044a524f30deba91fd577316edbcd4cae0b)。

## 云端长跑取证

候选优先在 GitHub Actions 标准托管环境运行。浏览器从隔离的空存储启动。Android 在模拟器全新安装这次构建的 APK，并读取实际 WebView。运行器使用真实时钟，记录提交、适用的 APK 或 WASM 哈希、当前阶段和调度器状态，按 10 秒采样、5 分钟保存检查点。测试探针只读取游戏状态，存档由正式序列化函数生成。工作流为初始化、终局确认和上传保留额外时间，游戏验收从新档启动计算真实 180 分钟。

发布验收分别核对玩法合法性、节奏、终局、终局后稳定和存档兼容。若编译或设备准备失败，游戏尚未开始。若同一候选成功启动并达到里程碑，证明的是对应平台和配置的实际运行。若已经达到终局，还要验证保存、重载等收尾行为。在一个平台通过的证据不会转移到另一个平台。

<span id="android-进度证据"></span><span id="旧成绩与新版本"></span><span id="接下来应该优化什么"></span><span id="延伸阅读"></span>

## 如何使用已有证据

[Web 默认配置长跑](https://github.com/OrekiDawson/AD-Oreki-Edition-Web/actions/runs/48285904819)、[浏览器 WASM 长跑](https://github.com/OrekiDawson/AD-Oreki-Edition-Web/actions/runs/48289098106)和 [Android WebView 长跑](https://github.com/OrekiDawson/AD-Oreki-Edition-Web/actions/runs/48292783345)各自绑定不同的候选和环境，可在运行回执中查看结果。

主工程候选 `9823088` 在 76 分 45.9 秒完成首次现实，但在 180 分钟内未结束游戏。另一候选 `74ed9318` 在同样的墙钟预算内完成三次永恒挑战 2，尚未到达首次现实。两趟运行体现了不同的瓶颈，可分别作为检查现实后推进和现实前成长的依据。[首次现实记录](https://github.com/OrekiDawson/Antimatter-Dimensions-Hyperfast/actions/runs/48777616746) · [永恒挑战记录](https://github.com/OrekiDawson/Antimatter-Dimensions-Hyperfast/actions/runs/48918945345)

旧 APK 的存档可用于复现单个永恒挑战，早期版本的计时也可用于寻找瓶颈。当前版本的通关结论须对应当前候选的真实新档和原版终局判据。

继续阅读：[自动化](/player/gameplay/automation) · [发布资格](/developer/current/release-status) · [存档兼容](/developer/troubleshooting/save-compatibility)
