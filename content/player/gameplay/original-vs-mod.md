---
title: "原版与 MOD"
description: "集中解释原版与 MOD 的数值、解锁、自动化和真实结算差异"
tags:
  - 玩法
  - 原版
  - MOD
aliases:
  - "/gameplay/original-vs-mod"
  - "/gameplay/mod-changes"
  - "/player/gameplay/mod-changes"
---

原版《反物质维度》是一场从十个反物质走向宇宙终局的漫长旅程。本 MOD 想缩短的是途中花在重复购买和等待上的时间，而不是在存档里直接写上「已经到达」。

## 数字怎样缩短等待

薇的入口是一个好例子。原版除了现实次数，还要求一组资源达到指定门槛。Web MOD 调低其中三项要求，但仍保留其他资源的检查。

下表比较固定原版源码与 2026 年 11 月 29 日读取的 Web 主分支源码，不是 Android 参数表，也不代表该提交已经部署。

| 条件 | 原版 | Web MOD |
| --- | ---: | ---: |
| 薇：现实次数 | 10000 | 60 |
| 薇：膨胀时间 | 1e320 | 1e30 |
| 薇：复制器 | 1e320000 | 1e20000 |
| 虚幻升级 15：反物质指数 | 1.5e12 | 1e8 |
| 虚幻升级 25：虚幻机器成本 | 1.6e15 | 5e9 |

现实次数门槛降低约 167 倍，膨胀时间门槛则相差 290 个数量级。但它们不能直接换算成游戏耗时，因为其他前置与资源增长速度依然影响进度。

虚幻升级 15 更能说明区别。Web MOD 缩放反物质指数，但仍检查本次现实的第一无限维度历史最大值为零。取得第一无限维度仍可能使这轮现实无法满足条件。降低难度，并不等于取消这道题。

以前的 MOD 资料还记录过莱特拉熵速率除数由 1e11 改为 2e7；该项此次未重新核验现行双端实现，不应据此计算当前挑战耗时。

## 谁在控制自动化

原版自动购买器各有自己的开关、购买模式和间隔。本 MOD 加入统一调度层，管理受管自动购买器的配置。Android 主分支源码的调度间隔为 1～60 秒，默认 10 秒；其所有权判据要求在下一次有效调度 tick 重新对账，不在同一 tick 反复写回。Web 主分支也有专门的托管状态实现。

玩家修改受管字段后，调度器会在下一次有效检查时按策略恢复配置。希望暂时自行操作，应先暂停 MOD 自动化总开关，再检查原版自动购买器自身的状态。

调度节拍不是游戏速度。一轮策略检查可以决定下一步购买，但维度生产仍有自己的时间与数值模型。更频繁地尝试并不能弥补挑战前置不足。详见[自动化](/player/gameplay/automation)。

## 三小时的旅程

约 180 分钟是本 MOD 的真实新档体验设计目标，而不是到达预定时间便开放新阶段的计时器。若时间到了却没有取得研究所需资源，就应改善生产与购买路线，而不是直接补写挑战或重置记录。

大坍缩留下 IP，永恒留下 EP，现实提供现实机器与符文。真正的结算才是成长的依据。[阶段进度](/player/gameplay/stage-progression)介绍不同重置之间的关系，[项目状态](/developer/current/project-status)记录真实节奏证据。

## 怎样选择攻略

原版机制仍是理解挑战、研究、生产链与重置收益的基础，但具体等待时间和数值门槛需要核对版本。Android 与 Web 的实现不同，不能把一个平台的源码参数套到另一个平台。参阅[平台差异](/player/gameplay/platform-differences)，更新前按[存档](/player/gameplay/saves)保留副本。

## 资料来源

- 原版（源码定位：IvarK/AntimatterDimensionsSourceCode@5409e320cecef96a917cca1dfb68f1f183e499ca/src/core/secret-formula/celestials/v.js；src/core/secret-formula/reality/imaginary-upgrades.js）。
- Web（源码定位：OrekiDawson/AD-Oreki-Edition-Web@cfc4960508c64f01bb8d201543817b8af33f295d/src/core/secret-formula/celestials/v.js；src/core/secret-formula/reality/imaginary-upgrades.js；src/core/oreki-managed-autobuyer-state.js）。
- Android（源码定位：OrekiDawson/AD-Oreki-Edition-Android@b0a8bcee487e78bbd59847feefafc75edfd40c5f/app/src/main/kotlin/kajfosz/antimatterdimensions/oreki/OrekiAutomationScheduler.kt；同目录 OrekiManagedAutobuyerAuthority.kt）。
- [原版社区 Wiki](https://antimatterdimensions.wiki.gg/wiki/Antimatter_Dimensions)。

固定源码说明相应提交的规则，不证明当前 APK、线上 Web 或新档通关已经通过运行验收。
