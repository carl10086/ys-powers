---
name: mr
description: 向一个或多个目标分支创建或更新 MR/PR，调用 pr 写正文，冲突时切临时分支隔离处理。
argument-hint: "<target-branch> [target-branch ...]"
disable-model-invocation: true
---

1. **前置校验**
   - 解析 `$ARGUMENTS` 为去重目标分支列表；为空则停下询问，不猜默认分支。
   - 确认当前为具名分支 `<source>` 且不在目标列表中；`git status` 有改动时列出清单，等用户确认后再 commit。
   - 按 `origin` 选 `glab` 或 `gh` 并确认已认证；`git fetch origin` 并核对每个 `origin/<target>` 存在。

2. **写正文**
   - 调用 `pr` skill，基于首个有差异目标分支的 diff 生成一份标题与正文，全批复用。

3. **逐目标处理 `<target>`**
   - `git rev-list --count origin/<target>..<source>` 为 `0` 时跳过。
   - 用 `git merge-tree --write-tree origin/<target> <source>` 预检：
     - **无冲突**：推 `<source>`（全批一次），源分支用 `<source>`。
     - **有冲突**：保持 `<source>` 原样，`git checkout -B mr/<target>/<source> origin/<target>` 并 `git merge <source>`；清晰冲突解完后展示 diff **等用户确认再** commit 并 `--force-with-lease` 推送，语义不明则停下询问；完成后切回 `<source>`（放弃则先 `git merge --abort`），源分支用 `mr/<target>/<source>`。
   - 已有同源到 `<target>` 的 open MR/PR 则更新标题与正文，否则新建。

4. **汇总**
   - 确认已切回 `<source>`，输出各目标的 `target`、`source`、状态（`created` / `updated` / `skipped`）与链接。

Targets: $ARGUMENTS
