---
title: "玩家常见问题"
description: "从下载、阶段推进到自动购买器、存档和版本差异，先找到对应问题，再进入详细排障"
tags:
  - FAQ
  - 玩家
aliases:
  - "/player/faq/platform-and-version"
  - "/faq/platform"
---

这里收集玩家真正会遇到的问题，先回答，再指向更详细的机制解释。

## 成长与重置

### 第一次无限就通关了吗？

没有。原版第一次大坍缩获得一个无限点数，开放后续升级与挑战。反物质变少不是失败，而是进入新的成长循环。详见[首次无限](/player/getting-started/first-crunch)。

### 为什么无限点数变少了？

先确认是否购买了无限升级或完成了永恒。如果 EP 增加、永恒记录发生变化，IP 减少可能是正常结算；购买升级也会消耗 IP。若没有对应操作，重新打开游戏后却丢失永久进度，则应按[存档](/player/gameplay/saves)排查。

### 永恒入口为什么打不开？

第一次大坍缩并不等于可以永恒。原版需要开放第八无限维度，并积累约 1.80e308 IP。核对当前按钮条件，页签出现不能代替结算。详见[阶段解锁](/player/gameplay/stage-gates)。

## 自动购买器

### 为什么设置又被改回去了？

本 MOD 的调度器管理受管自动购买器的启停、购买方式和间隔。手动修改受管字段后，下一次有效调度 tick 会按当前策略重新对账。

希望暂时自行操作，应先暂停 MOD 自动化总开关，再检查原版自动购买器自身状态，而不是反复修改受管字段。[自动化](/player/gameplay/automation)介绍详细机制。

### 间隔越短就越快吗？

不一定。调度器间隔决定检查策略的节奏，不等于资源增长速度。若缺少研究或挑战前置，再频繁地尝试也不会产生收益。先查当前资源、下一项升级价格与重置条件；若手动合法操作可以继续而自动化长期停滞，记录该操作和阶段。

### 挑战怎么反而变慢了？

挑战会改变规则。例如原版普通挑战 2 中，每次购买反物质维度或计数频率都会中断产出，随后逐渐恢复；不断购买反而可能降低收益。观察停止购买后的变化；若无法完成，可以先退出、取得更高永久加成再尝试。详见[挑战](/player/gameplay/challenges)。

## 安装与版本

### Android 更新不兼容怎么办？

不要先卸载旧应用。先在游戏内导出存档，保存到应用之外，再确认 APK 是否具有相同包名及兼容签名身份，版本是否允许覆盖安装。不同签名或较低的 versionCode 可能导致拒绝安装。

从[Android Releases](https://github.com/OrekiDawson/AD-Oreki-Edition-Android/releases)选择版本，具体操作见[Android 安装与升级](/player/download-and-version/android)。

### Web 为什么还是旧界面？

打开正式入口 [oreki.net](https://oreki.net/)，先普通刷新，再尝试浏览器支持的强制刷新。不要直接清除全部站点数据，因为其中可能有本地存档。若刷新无效，导出并保存存档后再排查缓存，详见[Web 游玩指南](/player/download-and-version/web)。

### 三小时一定可以通关吗？

不保证。约 180 分钟是新档体验设计目标；实际耗时受版本、设备、操作、速度与故障影响。稳定版优先用于日常游玩，预发布版更适合测试。[项目状态](/developer/current/project-status)记录实际验收情况。

## 存档与反馈

### 能直接把存档换到另一端吗？

本 MOD 追求与原版存档互通，但不保证任意版本组合都能导入。先保留独立备份，再用目标端的空存档槽（如可用）尝试导入。核对阶段、研究、成就、永久升级及自动购买器，正常关闭后重新打开确认保存结果。详见[存档](/player/gameplay/saves)。

### 报告卡关需要提供什么？

写清平台与版本、当前阶段、最后一次成功操作、预期与实际结果。例如「Android 某版本，完成第一次永恒后，时间维度仍不能购买，重新打开后现象相同」，比「自动化不动了」更容易定位。

先保护存档，可附去除个人信息的截图，不公开账号令牌、私人路径或包含个人信息的存档。

反馈：[Android Issues](https://github.com/OrekiDawson/AD-Oreki-Edition-Android/issues) · [Web Issues](https://github.com/OrekiDawson/AD-Oreki-Edition-Web/issues)。

## 资料来源

- 原版游戏内帮助（源码定位：IvarK/AntimatterDimensionsSourceCode@5409e320cecef96a917cca1dfb68f1f183e499ca/src/core/secret-formula/h2p.js）。
- [原版与 MOD](/player/gameplay/original-vs-mod)、[自动化](/player/gameplay/automation)、[存档](/player/gameplay/saves)、[下载与版本](/player/download-and-version/)。
