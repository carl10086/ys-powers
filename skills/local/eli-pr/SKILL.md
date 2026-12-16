---
name: eli-pr
description: Explain a PR/MR — module & code changes, runtime behavior, constraints, and evidence-backed risks — then hand off to eli for the visual HTML.
argument-hint: "[PR/MR URL or branch]"
disable-model-invocation: true
---

# eli-pr

取证并理清一次 PR/MR 的改动与风险，交给 `eli` 生成图解 HTML。

## Process

1. **Pin the diff.**
   - PR/MR URL：拉取描述、讨论与完整 diff。
   - 分支或提交：用 `git diff --merge-base <base>` 与 `git log <base>..HEAD --oneline`。
   - 读改动前后的代码和调用方确认实际行为。行为以代码为准；与描述或 ADR 冲突时标出。

2. **Map the change.**
   - 按模块与职责归类：新增、修改、重命名、删除、零改动复用，以及跨模块依赖变化（替代或移除）。
   - 列出模块内文件，核心业务与测试/配置/锁文件分开；批量同质删除按目录聚合。
   - 挑出 2–5 处决定行为或抽象边界的关键 diff 或核心契约。

3. **Trace behavior, constraints, and risks.**
   - 用一个具体场景串起改动后的执行路径、状态变化与关键分支，并说明为什么改。
   - 列出改动成立的约束，每条附一个违反它的反例。
   - 只列出有代码证据的风险（触发条件 → 影响面 → 后果）与过渡设计（当前职责 → 触发重议的条件）。

4. **Hand off to `eli`.**
   - 用当前上下文中的结论、具体场景和证据链接调用 `eli` 生成 HTML，回复实际路径。
   - 模块与代码变更部分参考 [`references/change-map.html`](references/change-map.html)。

## Rules

- 每条结论标明「代码事实」「推断」或「后续计划」，并指向代码或 PR 位置；无依据不写。

Topic: $ARGUMENTS
