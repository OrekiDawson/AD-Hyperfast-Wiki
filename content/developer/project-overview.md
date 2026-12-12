---
title: "MOD 项目地图"
description: "共享 Rust 核心、Web 界面、Tauri 客户端与旧 Android 资料的项目地图"
tags:
  - 开发入门
  - Android
  - Web
  - 架构
aliases:
  - "/getting-started/project-overview"
---

浏览器和原生客户端可以展示同一场游戏，却有不同的退出、休眠和存储方式。共享核心解决的是前一部分：同样的资源、阶段和玩家设置，应该得到相同的购买资格、重置结果和存档数据。平台适配层负责回答后一部分：应用什么时候离开前台，存在哪里，以及用户怎样升级。

<span id="android-适配边界"></span><span id="web-因果链"></span>

## 从入口跟到游戏规则

| 层次 | 从哪里读 | 职责 |
| --- | --- | --- |
| Web 界面 | `index.html`、`src/main.js`、`src/components/` | 显示游戏状态，接收点击与触控，加载游戏入口 |
| 现有游戏逻辑 | `src/game.js`、`src/core/` | 在 JavaScript 中执行尚未迁移的生产、购买、结算、存档和阶段判定 |
| 共享核心 | `crates/oreki-core/` | 在 Rust 中实现已迁移模块，向浏览器和打包客户端提供 WASM |
| Tauri 客户端 | `src-tauri/`、`scripts/prepare_tauri_assets.py` | 将 Web 界面与游戏资源打包进 Tauri 2，处理原生平台入口和生命周期 |

已合入主工程的 Rust 实现覆盖**托管节拍**和**离线模拟模式选择**。节拍由调用方传入单调时间、启停状态和周期；离线策略根据剩余毫秒数选择下一游戏帧、快速模拟或完整模拟。购买、扣费、重置和离线收益仍由现有游戏入口处理。Tauri 客户端与主工程的 Web 静态制品默认加载 WASM。本地源码服务可显式点选 WASM。加载或执行失败时，节拍按已有状态回退到 JavaScript。

迁移以完整模块为单位。先对照生产入口的结果、精度及存档表现，再一次切换调用入口并清理被替代的实现。浏览器游戏可以独立运行，正式网页由 GitHub Pages 提供静态文件。

<span id="构建与产物"></span>

## 开发到哪一步

- **原 Web 主线已有**：现有 JavaScript 游戏、自动化与存档路径继续工作。佩勒终局已恢复原版判据，并包含超大数值存档失败恢复。[Web PR #165](https://github.com/OrekiDawson/AD-Oreki-Edition-Web/pull/165)
- **候选已验证**：共享 WASM 托管节拍通过浏览器开局和输入序列对照。Android 双 ABI Debug APK 在 API 37 模拟器通过新装、冷启动和回到前台。主工程的 Web 静态制品完成构建，Windows x64 候选通过同次生成的安装器启动了应用。[Android 候选验收](https://github.com/OrekiDawson/AD-Oreki-Edition-Web/actions/runs/48291610795) · [主工程 Windows 验收](https://github.com/OrekiDawson/Antimatter-Dimensions-Hyperfast/actions/runs/48347045537) · [静态制品构建](https://github.com/OrekiDawson/Antimatter-Dimensions-Hyperfast/actions/runs/48363529380)
- **开发及计划**：JavaScript 游戏业务逐模块迁往共享 Rust 核心。优先验收 Web 和 Windows Tauri，Android 按构建、签名、升级、存档和专属改动验证，随后支持 Linux 与 macOS，预留 iOS 扩展。生产环境的 WASM 切换、正式 Android 覆盖升级和旧档迁移都需要各自验证。

<span id="三个仓库"></span><span id="如何选择阅读路径"></span>

## 代码和资料在哪里

[主工程](https://github.com/OrekiDawson/Antimatter-Dimensions-Hyperfast)由 Workspace 原地更名，承接游戏源码、任务和多平台发行。原 Web Git 历史已进入[主线迁移提交](https://github.com/OrekiDawson/Antimatter-Dimensions-Hyperfast/tree/5d0c30376c1b1b663fd79eb2e93af9afec25373f)。[现行静态发布仓](https://github.com/OrekiDawson/OrekiDawson.github.io)维护 oreki.net，主工程生成的静态制品在受信派发链和生产验收合格后切换上线。[旧 Web 源码仓](https://github.com/OrekiDawson/AD-Oreki-Edition-Web)已归档。[归档 Android 仓库](https://github.com/OrekiDawson/AD-Oreki-Edition-Android)保留原先的 Kotlin 适配、APK 和兼容资料。构建旧包或排查旧存档时，从[旧 Android 架构](/developer/architecture/android)进入。中文百科仍由 [Wiki 仓库](https://github.com/OrekiDawson/AD-Hyperfast-Wiki)独立部署。

继续阅读：[架构与机制](/developer/architecture/) · [Web 游戏循环](/developer/architecture/web) · [长跑与验收](/developer/current/project-status) · [构建与交付](/developer/build/)
