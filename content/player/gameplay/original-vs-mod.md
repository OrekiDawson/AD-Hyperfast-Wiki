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

如果把《反物质维度》的所有产量直接提高一百万倍，开局会变得很快，但一个颇有意思的问题也随之消失：第一颗星系到底值不值得买？原本要在生产与重置之间作出的选择，可能还没来得及理解，就已经被下一轮解锁盖过去了。

本 MOD 想缩短的是另一种时间：已经知道该怎样做，却还要重复执行很久才能看到新内容的时间。这个区别可以从几个具体改动看出来。下文数值对应文末固定源码中的 Web 版本，不是 Android 参数表。

## 一万次现实，还是六十次？

薇并不会因为玩家拥有许多现实机器就出现。她的入口需要六项条件同时成立，其中三项在本 MOD 的 Web 源码里发生了变化。

| 解锁条件 | 原版 | Web MOD |
| --- | ---: | ---: |
| 现实次数 | 10000 | 60 |
| 膨胀时间峰值 | 1e320 | 1e30 |
| 复制器峰值 | 1e320000 | 1e20000 |
| 永恒次数 | 1e70 | 1e70 |
| 总无限次数 | 1e160 | 1e160 |
| 现实机器 | 1e60 | 1e60 |

现实次数门槛降至原来的 0.6%，膨胀时间门槛降低了 290 个数量级。这两个数字却不能相加，也不能直接换算成通关时间：如果第六项条件尚未达到，前五项再高也没有用。

这道门也可以当作一道逻辑题：假如已有 60 次现实、膨胀时间和复制器都足够，唯独现实机器只有 1e59，那么把现实次数再增加到 600 次，仍然打不开门。六项条件没有可以相互抵扣的「总分」。先找没有满足的那一项，比追着增长最快的数字跑更有用。

更值得注意的是，薇真正有意思的内容在门后。她的成就会要求玩家改变平常的成长方式，空间之理又让原本互斥的研究能够共同出现。降低入口门槛，是为了更早开始解题，而不是直接填写答案。[天神](/player/gameplay/celestials)与[原版薇](/player/original/ow-v)分别介绍她在整个游戏中的位置及具体条件。

## 不能买第一无限维度

虚幻升级 15 的要求很反常：反物质要达到极高的数量级，但本次现实从未拥有过第一无限维度。

| 改动 | 原版 | Web MOD |
| --- | ---: | ---: |
| 虚幻升级 15：反物质指数门槛 | 1.5e12 | 1e8 |
| 虚幻升级 25：虚幻机器成本 | 1.6e15 | 5e9 |

第一行是反物质的十进制指数，不是反物质数量本身。即便新门槛比原版低得多，只要这轮现实曾取得第一无限维度，增加再多反物质也不会重新满足条件。普通自动购买策略在这里甚至可能成为障碍。

这正是本 MOD 应当保留的困难：知道哪些升级不能买、哪些规则必须遵守。降低阈值和代替玩家完成特殊要求，是两件不同的事。具体升级效果见[原版虚幻升级](/player/original/ow-imaginary-upgrades)。

## 莱特拉的平方律

莱特拉的特殊现实又是另一种等待。它不是单纯在比较累计反物质，而是让熵逐渐增长到 1。设反物质为 AM，令十进制对数为 $x=\log_{10}(AM+1)$，基础每秒熵增长为：

$$v=\frac{\min((x/d)^2,100)}{200}.$$

原版除数 $d=10^{11}$，所列 Web MOD 源码改成 $2\times10^7$。两者相差 5000 倍，因此在相同反物质且未触及上限时，熵增长速度可相差 2500 万倍。到了上限，继续增加反物质不会再提高这一项速度。

![莱特拉熵增长速度与反物质指数的理论关系](/static/莱特拉熵增长对比.svg)

*图：两种固定源码参数下的理论曲线，双对数坐标。纵轴为熵每秒增长量，最高为 0.5；并非实际挑战用时。*

例如，假设反物质始终维持在 1e100000000，且只比较上述公式：

| 参数 | 每秒熵增长 | 从零积满的理论时间 |
| --- | ---: | ---: |
| 原版 | 5e-9 | 2e8 秒 |
| Web MOD | 0.125 | 8 秒 |

这不是实际通关计时，因为真正的反物质还会随游戏推进而改变。但它说明了为何后期某个公式的小改动可能比统一提高普通维度倍率更有效，也说明不能把 Web 的数值直接套到 Android 发行包上。

## 把重复操作交给谁

自动购买器原本负责重复执行同一项操作，调度器则负责判断这一阶段该追求什么。比如有足够 IP 时，玩家可能需要买永久升级，也可能需要攒够下一项无限维度的价格；一个只会见钱就花的购买器，并不知道两者哪一个更接近永恒。

本 MOD 的现行设计由调度器独占受管配置。开启托管后，玩家的修改在下一有效 tick 按策略恢复；关闭独立总开关即可停止托管。默认 10 秒、可设 1～60 秒的是策略节拍，而非游戏时间倍率。Android 固定实现中仍存在自动永恒的关闭闩锁，属于实现与这一设计之间的差距，详见[自动化](/player/gameplay/automation)。

## 不必给生产链投币

原版中的商店货币 STD、购买乘数和广告效果，在本 MOD 中不再承担加速游戏的职责。Android 的商店策略关闭购买及广告效果，同时保留旧 STD 记录；Web 的购买乘数返回 1，付费时间跳入口也被关闭。

这里有个存档上的区别：取消付费加成不等于删除存档里的旧购买记录。保留历史信息是为了不损害原版与同平台 MOD 的存档互通目标。跨平台导入则需要另行验证，迁移前请阅读[存档](/player/gameplay/saves)。

## 三小时的设计

| 真实时间 | 希望玩家体验的内容 |
| --- | --- |
| 0～30 分钟 | 建立生产链、快速成长 |
| 30～75 分钟 | 无限与永恒 |
| 75～130 分钟 | 现实与主要天神 |
| 130～165 分钟 | 后期挑战与佩勒 |
| 165～180 分钟 | 最终突破与收尾 |

三小时不是在存档里埋下五个定时器。如果第 75 分钟还没有满足现实的前置，正确的办法是改善前面的生产与研究路线，而不是让现实按钮按时出现。这也是为什么同一份时间规划，不能用来证明每一个版本都能通关。实际体验与发行状态见[项目状态](/developer/current/project-status)。

## 资料来源

- 原版源码（源码定位：IvarK/AntimatterDimensionsSourceCode@5409e320cecef96a917cca1dfb68f1f183e499ca/src/core/secret-formula/celestials/v.js）；同一提交的 src/core/secret-formula/reality/imaginary-upgrades.js 与 src/core/celestials/laitela/laitela.js。
- Web MOD（源码定位：OrekiDawson/AD-Oreki-Edition-Web@cfc4960508c64f01bb8d201543817b8af33f295d/src/core/secret-formula/celestials/v.js）；同一提交的 src/core/secret-formula/reality/imaginary-upgrades.js、src/core/celestials/laitela/laitela.js、src/core/shop.js、src/core/oreki-managed-autobuyer-state.js。
- Android（源码定位：OrekiDawson/AD-Oreki-Edition-Android@b0a8bcee487e78bbd59847feefafc75edfd40c5f/app/src/main/kotlin/kajfosz/antimatterdimensions/oreki/OrekiShopRules.kt）；同目录的 OrekiManagedAutobuyerAuthority.kt、OrekiAutoEternityAdoption.kt 与 OrekiStageAuto.kt。
- 项目规则：上述 Android、Web 固定提交的 AGENTS.md，以及 OrekiDawson/AD-Oreki-Edition-Workspace@0f469641b5511d263ab41440fbe378661db7d336 的 AGENTS.md。

另见[双端差异](/player/gameplay/platform-differences)、[特殊现实](/player/gameplay/celestial-realities)与[原版 Wiki 译文](/player/original/)。
