---
name: eli-pr
description: Explain a PR/MR — which modules and files changed, how and why, what constrains the change, and where it can fail — then hand the findings to the eli skill to produce the visual HTML.
argument-hint: "[PR/MR URL or branch]"
disable-model-invocation: true
---

# eli-pr

查清一次 PR/MR 改了什么、怎么改、为什么改、哪里会出事，再把结论交给 `eli` 做成图解页面。`eli-pr` 负责取证和取舍，不负责页面。

## Process

1. **确定范围。** 读 PR/MR 描述和完整 diff，把改动归到模块和职责：哪个模块新增、修改、删除，跨模块边界是否变化。再列模块内的文件，区分新增、修改、删除。测试、生成物、纯格式化和纯配置改动只归类，不解释。读改动前后的代码和调用方，确认实际行为，不只看 diff 文本。
2. **说明 how and why。** 对每处会改变行为的改动回答：
   - 改的是哪个模块、哪个文件、哪段代码；
   - 怎么改：执行路径、状态变化、写入与失败分支、调用方观察到什么；
   - 为什么改：解决什么问题。
   证据优先级：行为以最终代码为准；PR 描述、讨论、ADR 只说明意图。两者冲突时按代码写，并标出冲突。
3. **写清约束。** 这次改动引入或依赖的规则：什么必须成立、什么状态不写、什么才算成功、哪些结果不保证。每条给一个会违反它的反例。
4. **找风险点。** 逐个检查异步、失败、部分成功、重复、并发、可观测性，只保留有证据且影响判断的点。每条写触发条件 → 谁受影响 → 实际后果。再找有证据的临时或占位设计：现在承担什么、还缺什么、什么条件会迫使重议。
5. **区分事实等级。** 每条结论标为代码事实、推断，或作者明确的后续计划。没有依据的不写。
6. **交给 `eli`。** 读取同级的 `../eli/SKILL.md` 并按它执行，把前五步的结论直接作为 `$ARGUMENTS`：一句主旨、一个具体场景，然后是模块与概念、行为变化、约束、风险点、过渡设计，附关键文件路径和 PR/MR 链接。模块和文件是定位用的，不逐文件复述 diff。不写中间文件。回复 `eli` 写出的 HTML 实际路径。

完成条件：每个改动文件都被归类；每条 how、约束和风险都能指到代码或 PR/MR 位置；交给 `eli` 的内容里事实、推断、计划分开标。

Topic: $ARGUMENTS
