---
title: "自动化所有权"
description: "从 Android Kotlin 源码理解自动购买器何时让路、何时恢复，以及为什么状态所有权不能由一个开关代替"
tags:
  - 架构
  - 自动化
  - Android
  - 排障
---

同一个布尔值从 true 变成 false，可以表示四件完全不同的事：玩家暂停托管、阶段策略暂时禁止大坍缩、原版重置清空了购买器状态，或者某项配置在两次调度检查之间被修改。仅凭开关当前值，无法判断下一步应该恢复它还是保持不变。

本 MOD 的现行所有权规则是调度器独占受管配置，在下一有效 tick 对账；独立总开关关闭即停止托管。本文从 Android 的历史实现（固定提交 1ec0c9c）和较新固定提交 b0a8bce 出发，解释实现从意图闩锁到独占策略的迁移，以及为何单项开关不能直接充当所有权判据。

## 一个开关，三种状态

不妨把某个自动购买器抽象成三个值：

| 状态 | 回答的问题 |
| --- | --- |
| 实际值 | 游戏当前显示的启停状态是什么？ |
| 目标值 | 当前阶段策略希望它是什么状态？ |
| 写入资格 | 本次调度是否允许更新它？ |

如果实际值为 false、策略目标为 true，但 MOD 总开关已关闭，就不能写入 true。相反，托管开启、阶段合法且新的配置 tick 已到时，实际值与目标值不同才构成对账的理由。

这种拆分在历史 Kotlin 结构中分别体现为意图读取、目标判据和调度执行闸门。它们不是同一个 API 的三个名字。

![自动购买器所有权的读取、判定、写入与反馈关系](/static/自动化所有权数据流.svg)

*图：状态所有权的概念模型；不是对单个 Kotlin 方法的逐行调用图。*

## 历史闩锁为何留下痕迹

固定历史提交 1ec0c9c 中，`OrekiPlayerIntent.refresh()` 读取 MOD 和原版总开关，原版总开关关闭时登记 `masterPlayerDisabled`。`mayTouchAutobuyers()` 根据这份意图判断是否让路，但不能取代对两个总开关实际状态的检查。

单项状态则有两类记忆：`managedActivePendingAt` 保存恢复时间，`playerClosedKeys` 保存明确关闭的意图。前者回答「什么时候恢复」，后者回答「是否允许恢复」。历史实现中的后一种记忆不能直接继承为当前产品契约。

较新固定提交 b0a8bce 已在大坍缩策略里把 `playerClosedCrunch` 固定为 false，并在受管对账路径清除旧单项闩锁。另一方面，`OrekiAutoEternityAdoption` 仍持久化 `userClosed`，且明确关闭后会阻止通常的自动恢复；满足条件的现实复位才可能重新接管。于是两个购买器即使表现为同一个 false，背后的恢复路径却不一样。这是需要消除的实现差距，而不是新的产品授权。

## 永远到不了的第十秒

历史 pending 机制仍提供一个值得保留的工程经验。`noteManagedActiveDisabled()` 只在首次观察到差异时登记到期时间，`consumeManagedActiveRestoreDue()` 到期后消费一次，`clearManagedActivePending()` 或 `clearAllManagedActivePending()` 在不再适用时清除登记。

假设首次观察发生在第 0 秒，恢复时间为第 10 秒。如果每次观察都将到期时间重新设为「当前时间加 10 秒」，第 1 秒会推迟到 11 秒，第 2 秒又推迟到 12 秒；只要观察频率足够高，恢复就永远不会发生。这就是为何重复读取与重复预约必须分离。

在独占托管契约中，核心不是延长玩家意图的有效期，而是下一有效 tick 对账；暂停托管后也不应让历史预约绕过重新判断。

## 判据不应直接写入

`OrekiManagedAutobuyerAuthority` 把目标计算做成纯判据。`isNewConfigTick(tickId, lastAppliedTickId)` 要求正的 tick 且不同于已应用 tick；`activeNeedsWrite(actual, target)` 只比较两个值。`effectiveCrunchTarget(wantCrunch, ownedByMod, pausedByStagePolicy)` 则在策略想要大坍缩、未被其他阶段接管且未被阶段策略暂停时返回 true。

| wantCrunch | ownedByMod | pausedByStagePolicy | 目标 |
| --- | --- | --- | --- |
| true | false | false | true |
| true | true | false | false |
| true | false | true | false |
| false | false | false | false |

注意最后一列还不是写入许可。在同一个 tick 重复对账，或总开关已经停止托管时，不能因为目标不同就直接调用 `GameApi`。

`OrekiAutomationScheduler.allow(taskId)` 在历史固定实现中再检查 MOD 与原版总开关、任务注册、同帧名额、失败冷却、no-op 静默窗、全局节拍及预约。配置对账资格与具体游戏动作许可应分别检查，不能用其中一个判断代替另一个。

<details>
<summary>想一想：同一个 tick，谁该写第二次？</summary>
<p>假设某配置实际值为 false，目标值为 true，当前 tick 为 42。第一次对账成功写入后，已应用 tick 也成为 42；同拍若界面再次改变实际值，纯判据仍应拒绝重复对账。下一次有效 tick 到来时再重新读取实际状态、目标和总开关。这是独占托管节拍的示意，不是对所有发行版执行路径的断言。</p>
</details>

## 一次调用的结果

`beginFrame()` 建立本帧记账边界。真正调用购买、重置等原版入口后，`noteActed()`、`noteNoop()`、`noteFail()` 分别记录有效进度、无变化与失败，并释放预约。这里的价值不只是统计：如果无效的购买也占满有效动作的全局节拍，别的购买器可能永远没有机会执行。

排查「关闭后未恢复」应先读取实际值、目标值、总开关、当前 tick 与已应用 tick；涉及旧实现再检查单项闩锁和 pending 生命周期。若配置已正确却没有实际购买，转向动作任务 ID、`allow()` 拒绝原因及结果回报。把这些状态分开，便能区分没有写入资格、策略本就要求关闭、以及配置已恢复但购买条件未满足。

修改时，纯判据可用固定输入验证，历史闩锁与预约需要检查登记、消费和清理；设备上还应以相应候选 APK 核对下一有效 tick 的配置恢复，以及关闭总开关后不再托管。三者各自回答不同问题。

## 相关条目与源码入口

- [调度器状态机](/developer/architecture/scheduler-state-machine)：解释任务选择、重置和进度死锁，不替代本页的所有权边界。
- [Android GUI 同步桥](/developer/architecture/android-gui-sync)：解释状态如何到达界面。
- [Android 架构](/developer/architecture/android)：查看构建输入、运行时和 `GameApi` 的总体关系。
- `OrekiPlayerIntent.kt`（源码定位：OrekiDawson/AD-Oreki-Edition-Android@1ec0c9cadd803f8f4e0e1c0e743c3557ab15a545/app/src/main/kotlin/kajfosz/antimatterdimensions/oreki/OrekiPlayerIntent.kt）：玩家意图、pending 和关闭闩锁。
- `OrekiManagedAutobuyerAuthority.kt`（源码定位：OrekiDawson/AD-Oreki-Edition-Android@1ec0c9cadd803f8f4e0e1c0e743c3557ab15a545/app/src/main/kotlin/kajfosz/antimatterdimensions/oreki/OrekiManagedAutobuyerAuthority.kt）：托管目标的纯判据。
- `OrekiAutomationScheduler.kt`（源码定位：OrekiDawson/AD-Oreki-Edition-Android@1ec0c9cadd803f8f4e0e1c0e743c3557ab15a545/app/src/main/kotlin/kajfosz/antimatterdimensions/oreki/OrekiAutomationScheduler.kt）：执行节拍、预约和结果记账。

- 较新固定源码：OrekiDawson/AD-Oreki-Edition-Android@b0a8bcee487e78bbd59847feefafc75edfd40c5f/app/src/main/kotlin/kajfosz/antimatterdimensions/oreki/ 下的 OrekiStageAuto.kt、OrekiAutoEternityAdoption.kt；用于区分现行设计和历史实现。
