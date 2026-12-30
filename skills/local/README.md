# Local skills

本目录由 ys-powers 直接维护，不对应 Matt 或 pstack 的 pinned upstream snapshot。

当前内容：

- `eli/`：面向代码、文档与架构的中文解释能力。
- `eli-pr/`：查清 PR/MR 改了哪些文件、代码，怎么改和为什么改，再交给 `eli` 生成图解页面。
- `eli5/`：生成自包含 HTML 视觉解释的本地适配。
- `ddd-craft/`：把领域定义、领域行为和领域约束整理成一页静态 HTML 草稿。
- `mr/`：向一个或多个目标分支创建或更新 MR/PR，复用 `pr` skill 写正文，冲突时自动切临时分支隔离处理。
- `rsi-code/`：先与用户对齐目标，再由独立 Reviewer 每轮运用 `codebase-design` 审查最新变更，主 Agent 实施并验证优化，连续三轮无实质收益后停止。
- `sync-matt/`：检查并同步 `skills/matt/` 上游更新，保护本地例外并执行文件 hash 级精确校验。
- `answer-me-with-html/`：手动调用的单页 HTML 答案生成器，基于 [QingYunA/answer-me-with-html](https://github.com/QingYunA/answer-me-with-html) 的 `dd02b7a5bdb11f8a4fdcb611b20f81f85fb15697`，保留上游功能，改为仅允许用户显式调用。

Local skill 可以按本仓库需要演进；若未来改为同步某个上游实现，应迁移到对应来源目录并记录 upstream URL 与 pinned commit。
