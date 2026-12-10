# Wiki GitHub 合并门禁

本页记录仓库 `OrekiDawson/AD-Oreki-Wiki` 的合并保护目标和实际配置核验方法，供 Codex Lead / Wiki 专职 Subagent 执行。**修改本文件不会自动启用 GitHub Ruleset。** 只有 GitHub 服务端配置成功并重新读取确认后，才能称“已上锁”。

## 目标规则

默认分支 `main` 通过 GitHub 原生 Ruleset 执行以下要求。

1. **必须经过 Pull Request**：禁止直接推送到 `main`；禁止强推和删除。无需额外强制第二位文笔审稿人，批准人数保持现行明确授权的值；不要把 Kody Review 自动伪装成人工批准。
2. **必需检查**。GitHub Actions 发布两个独立检查。`Wiki PR CI` 来自 `KB PR check`，验证翻译许可、内容、Quartz 构建及产物。`Kody Review Gate` 来自 `核验 Kody 审查`，验证同一 HEAD 的官方审查或可信自动依赖更新路径。两项均须满足 Ruleset。必需检查要求分支包含最新 main，避免主干前移后沿用旧基线的回执。
3. **审查线程锁**：启用 `Require conversation resolution before merging`（Ruleset API 中的 `required_review_thread_resolution: true`）。所有尚未解决的 inline review thread（包括 Kody 等审查者留下的线程）都要实质处理，再由有权限者在 GitHub 标为已解决；不能只回复一句“已修复”或关闭 Issue 就当作线程归零。
4. **无管理员绕过**：不设置可绕过者；已有 Ruleset 时先核对优先级与保护覆盖，不破坏既有实际约束。确认旧自动化帐号/Pages 部署是否会受影响，只对 `main` 的入站代码进行保护。

**注意：**此处的线程锁是 GitHub 原生 Review Thread 合并限制，不是给 PR 评论“加锁”、锁定 Issue、禁止讨论或强制收取一次 Kody 费用。它不等于 Kody 审查结果、作者事实核验、CI 结果或真实网站上线验证。

## 服务端配置步骤

使用具备 **Administration / Edit repository rules** 权限的 GitHub 登录：

1. 打开仓库 **Settings → Rules → Rulesets**，新增 `New branch ruleset`；名称建议 `wiki-main-protection`，目标为默认分支 `main`，Enforcement 选 **Active**。
2. 选择 Require a pull request before merging、Restrict deletions、Block force pushes。
3. 在 Require status checks to pass 中核对 **`Wiki PR CI`** 和 **`Kody Review Gate`**，两项的来源均为 **GitHub Actions**。Kodus App 发布的 `Kody Code Review` 是审查门禁验证的上游回执。
4. 启用 **Require conversation resolution before merging**。不要通过设置“一个审批人”来代替解决 Review Threads；它们是不同约束。
5. 认真核对 bypass 列表，保持无绕过者，然后保存。该项需要实际的 GitHub 仓库管理权限；仅提交规则文件或 CI 绿灯**不会**自动开启保护。

GitHub 官方说明：[配置规则集](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository)、[关于受保护分支](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)。

## 生效核验

以 GitHub API 或仓库管理 UI 核对：

- `GET /repos/OrekiDawson/AD-Oreki-Wiki/rulesets` 返回目标规则集且 `enforcement=active`；
- 核对 `conditions.ref_name` 命中 `main`，`required_review_thread_resolution=true`，两个必需检查名称与来源准确，且禁止 `deletion` 与 `non_fast_forward`。
- 从实际 PR 核对两项检查是否出现，并用真实失败或未解决的线程回读合并阻断状态。
- Kody 有效结果、作者核查、必要 CI、分支保护和 Pages 部署分别记录，互不冒充通过。

权限不足、Ruleset 不存在、配置与说明不一致或无法执行测试时，记录 `PROTECTION_BLOCKED` 与实际阻断原因，不得宣称已经“启用”。不要通过将检查设为可选、跳过提交状态或管理员绕过来掩盖失败。

## 可信自动依赖更新

GitHub API 必须同时确认 Dependabot 固定账号、同仓 PR、有效机器人签名、精确 HEAD 及其唯一的开放主干 PR 归属。只允许根目录锁文件与依赖声明差异。分支名称、作者字符串和标签不提供授权。其他差异按普通 PR 执行独立 Kody 审查。GitHub 检查按 SHA 保存；同一 HEAD 关联多个开放主干 PR 时，先让各 PR 使用独立受审提交，再重新核验。

构建与发布均使用仓内的实际依赖锁。依赖 PR 在只读 `pull_request` 工作流运行安装、Quartz 构建、测试和桌面及移动浏览器验证。依赖安全检查阻止 npm 高危或严重告警。新增或变更的锁文件条目核对可验证来源、完整性摘要及明确许可证，对已有的同包同许可证版本延续现行口径，其他待确认许可证进入人工处理。

可信的主干工作流仅用 GitHub API 核对 PR 身份、差异与精确 CI 回执。全部适用检验通过且 Ruleset 实际要求基于最新 main 时，`Kody Review Gate` 在受验 HEAD 和该 PR 当前测试合并提交记录「可信依赖更新 · Kody 不适用」的 `neutral` 回执。GitHub 重新生成测试合并提交时仍可核验稳定的 HEAD 回执。官方 Kody 结果按原样保留。PR 更新、CI 完成、主干更新和受信审查事件会重新评估。合并前复核最新基线和审查线程。

## 修改与维护

当 CI Job 名称、触发器、分支名或 Ruleset 被调整时，**同时更新本页、`AGENTS.md` 和实际 GitHub Ruleset**；先在新 PR 中核验正确的检查上下文，避免出现一个永远等不到的 Required Check。仓库 CI 只负责文档、许可、Quartz、网站生成物等机器验证；编辑质量、Kody 和线上 HTTPS/移动端按原规则各自验收。
