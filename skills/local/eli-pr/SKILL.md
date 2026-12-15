---
name: eli-pr
description: Explain a PR/MR — which modules and files changed, how and why, what constrains the change, and where it can fail — then hand the findings to the eli skill to produce the visual HTML.
argument-hint: "[PR/MR URL or branch]"
disable-model-invocation: true
---

# eli-pr

查清一次 PR/MR 改了什么、怎么改、为什么改、哪里会出事，再把结论交给 `eli` 做成图解页面。`eli-pr` 负责取证和取舍，不负责页面。

## Process

1. **确定范围。** 读 PR/MR 描述和完整 diff，把改动归到模块和职责：哪些模块新增、修改、删除或零改动复用，跨模块依赖如何变化（替代或移除）。列出模块内文件，区分新增、修改、重命名、删除，并将核心代码与测试、配置、锁文件分开归类；批量同质删除按目录聚合。读改动前后的代码和调用方确认实际行为，挑出 2–5 处决定行为或抽象边界的关键 diff 或核心契约。
2. **说明 how and why。** 对每处会改变行为的改动回答：
   - 改的是哪个模块、哪个文件、哪段代码；
   - 怎么改：执行路径、状态变化、写入与失败分支、调用方观察到什么；
   - 为什么改：解决什么问题。
   证据优先级：行为以最终代码为准；PR 描述、讨论、ADR 只说明意图。两者冲突时按代码写，并标出冲突。
3. **写清约束。** 这次改动引入或依赖的规则：什么必须成立、什么状态不写、什么才算成功、哪些结果不保证。每条给一个会违反它的反例。
4. **找风险点。** 逐个检查异步、失败、部分成功、重复、并发、可观测性，只保留有证据且影响判断的点。每条写触发条件 → 谁受影响 → 实际后果。再找有证据的临时或占位设计：现在承担什么、还缺什么、什么条件会迫使重议。
5. **区分事实等级。** 每条结论标为代码事实、推断，或作者明确的后续计划。没有依据的不写。
6. **调用 `eli`。** 用当前上下文中的结论、具体场景和证据链接调用 `eli` 生成 HTML，回复实际路径。模块与代码变更部分读取 [`references/change-map.html`](references/change-map.html) 作为布局与交互参考。

完成条件：每个改动文件都被归类；每条 how、约束和风险都能指到代码或 PR/MR 位置；交给 `eli` 的内容里事实、推断、计划分开标。

Topic: $ARGUMENTS
