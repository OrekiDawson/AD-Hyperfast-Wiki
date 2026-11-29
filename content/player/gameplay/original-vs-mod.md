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

把《反物质维度》改造成约三小时的一趟旅程，难题并不是把所有倍率同时调大。早期维度生产、无限后的挑战与最后的天神，等待时间的成因各不相同。本 MOD 缩短重复劳动和部分资源积累过程，但保留真正的购买、挑战、重置与通关。

本文区分长期设计约定与实际源码。下文数值适用于所列固定源码版本，不是 Android 参数表，也不保证已部署到公开发行版。

## 薇的六道门

即使每次现实收益提高十倍，现实次数也未必增长十倍。以薇为例，原版要求六项解锁条件同时满足；Web MOD 调整了其中三项。

| 机制 | 原版 | Web MOD 源码 |
| --- | ---: | ---: |
| 现实次数 | 10000 | 60 |
| 膨胀时间峰值 | 1e320 | 1e30 |
| 复制器峰值 | 1e320000 | 1e20000 |

现实次数门槛缩小至原来的 0.6%，但游戏时长不会因此自动缩至 0.6%。其他三项门槛、全部实际结算以及后续薇成就仍要完成。这里改变的是进入玩法的准备成本，而不是赠送玩法的结果。

## 后期的数值取舍

| 机制 | 原版 | Web MOD 源码 |
| --- | ---: | ---: |
| 虚幻升级 15 的反物质指数门槛 | 1.5e12 | 1e8 |
| 虚幻升级 25 的成本 | 1.6e15 | 5e9 |
| 莱特拉熵公式中的除数 | 1e11 | 2e7 |

第一行比较的是反物质的十进制指数，不是反物质数量本身。虚幻升级 15 仍要求本次现实的第一无限维度历史最大值为零；若已经取得第一无限维度，即使反物质够多，也无法通过这一轮的条件。第二行降低购买所需的虚幻机器；第三行改变特殊现实中熵增长的速度。

原版莱特拉的熵增长公式把反物质对数除以该除数，再平方并限制上界。在其他条件相同、未触及上界时，改变除数会产生平方级的速度差异，而不只是简单地增加一个普通速度倍率。玩家仍须真正完成特殊现实。

这些数值描述所列 Web 源码版本，不代表 Android 发行 APK 具有相同参数。

## 谁在操作购买器

原版自动购买器主要解决「什么时候执行购买」；MOD 调度器还要解决「现在优先推进哪个目标」。项目现行约定是：开启托管时，由调度器独占自动购买器配置，玩家的修改在下一有效 tick 按合法状态重新计算恢复。独立总开关关闭后停止托管，不擅自重新开启。

调度周期可设 1～60 秒，默认 10 秒，这不是每个原版自动购买器的购买间隔。Android 的受管权限代码也明确按新的 tick 对账，不在同一个 tick 重复写入。Android 固定提交中的自动永恒托管仍有玩家关闭闩锁，说明实现与独占托管目标存在差距；不能把目标当作已发布行为。具体见[自动化](/player/gameplay/automation)。

## 为什么没有商店

本 MOD 的设计移除付费商店、支付及商店或广告加成，避免玩家的成长速度取决于额外购买。

Android 商店策略代码关闭购买与广告效果，并让旧 STD 记录按原值读取；Web 商店代码把购买乘数返回为 1，关闭购买和付费时间跳入口。保留历史购买数据的目的，是避免使用 MOD 破坏原版存档，而不是让旧付费效果继续生效。

原版与同平台 MOD 的双向兼容是设计目标，不等于 Android 与 Web 的所有存档都能直接互读。迁移请查[存档](/player/gameplay/saves)。

## 三小时不是倒计时

| 真实时间 | 体验目标 |
| --- | --- |
| 0～30 分钟 | 建立生产链、快速成长 |
| 30～75 分钟 | 展开无限与永恒 |
| 75～130 分钟 | 现实与主要天神 |
| 130～165 分钟 | 后期挑战与佩勒 |
| 165～180 分钟 | 最终突破与收尾 |

到了第 75 分钟，若现实研究仍未满足条件，就不能直接得到一次现实结算。时间表是调节体验的目标，不是游戏解锁条件。新版本是否达到目标，见[项目状态](/developer/current/project-status)；历史成绩不能替当前 APK 背书。

## 资料来源

- 原版源码（源码定位：IvarK/AntimatterDimensionsSourceCode@5409e320cecef96a917cca1dfb68f1f183e499ca/src/core/secret-formula/celestials/v.js）；同一提交的 src/core/secret-formula/reality/imaginary-upgrades.js 与 src/core/celestials/laitela/laitela.js。
- Web MOD（源码定位：OrekiDawson/AD-Oreki-Edition-Web@cfc4960508c64f01bb8d201543817b8af33f295d/src/core/secret-formula/celestials/v.js）；同一提交的 src/core/secret-formula/reality/imaginary-upgrades.js、src/core/celestials/laitela/laitela.js、src/core/shop.js、src/core/oreki-managed-autobuyer-state.js。
- Android（源码定位：OrekiDawson/AD-Oreki-Edition-Android@b0a8bcee487e78bbd59847feefafc75edfd40c5f/app/src/main/kotlin/kajfosz/antimatterdimensions/oreki/OrekiShopRules.kt）；同目录的 OrekiManagedAutobuyerAuthority.kt、OrekiAutoEternityAdoption.kt 与 OrekiStageAuto.kt。
- 项目规则：上述 Android、Web 固定提交的 AGENTS.md，以及 OrekiDawson/AD-Oreki-Edition-Workspace@0f469641b5511d263ab41440fbe378661db7d336 的 AGENTS.md。

另见[双端差异](/player/gameplay/platform-differences)、[特殊现实](/player/gameplay/celestial-realities)与[原版 Wiki 译文](/player/original/)。
