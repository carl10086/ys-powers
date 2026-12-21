---
name: mr
description: 向一个或多个目标分支创建或更新 MR/PR，复用 pr skill 写正文，冲突时自动切临时分支隔离处理。
argument-hint: "<target-branch> [target-branch ...]"
disable-model-invocation: true
---

# mr

向指定的一个或多个目标分支创建/更新 MR/PR。

## 流程

1. **校验参数与前置条件（全部通过后再继续）**
   - 从 `$ARGUMENTS` 解析目标分支列表（去重保序）；为空则停下询问目标分支，不猜测默认分支。
   - 确认当前处于具名分支 `<source>`（`git symbolic-ref --short HEAD`）；若处于 detached HEAD 或 `<source>` 在目标列表中，停下说明。
   - 检查 `git status --porcelain`：有未提交改动时列出清单并询问是否先 commit，经用户确认后再提交。
   - 按 `git remote get-url origin` 识别平台（GitLab 用 `glab`，GitHub 用 `gh`），确认 CLI 可用且已认证。
   - 执行 `git fetch origin`，核对每个 `origin/<target>` 存在；缺失则停下报告。

2. **生成正文**
   - 调用 `pr` skill（使用当前 runtime 的按名调用机制，如 `Skill` tool `"pr"` 或 `read skill://pr`），基于首个有差异目标分支的 diff 生成一份标题与正文；本批所有目标分支复用此标题与正文。

3. **逐个目标分支处理 `<target>`**
   - **跳过无差异**：若 `git rev-list --count origin/<target>..<source>` 为 `0`，记为 `skipped (no commits ahead)`。
   - **只读冲突预检**：执行 `git merge-tree --write-tree origin/<target> <source>`：
     - **退出码 0（无冲突）**：`git push -u origin <source>`（本批仅需推一次），以 `<source>` 作为 MR/PR 源分支。
     - **非零（有冲突）**：保持 `<source>` 原样，基于 `origin/<target>` 切出隔离分支 `git checkout -B mr/<target>/<source> origin/<target>` 并执行 `git merge <source>`。清晰的冲突尝试解决并展示解决后的 diff，**等用户确认后再**完成 merge commit 并 `git push -u origin mr/<target>/<source> --force-with-lease`；语义不明确的冲突直接停下询问。处理完后切回 `<source>`（若放弃该目标先 `git merge --abort`）。以 `mr/<target>/<source>` 作为该目标的 MR/PR 源分支。
   - **创建或复用 MR/PR**：先查 `(源分支 -> <target>)` 是否已有 open MR/PR；已有则更新标题与正文并记录链接，否则新建并记录链接。

4. **恢复与汇总**
   - 若当前不在 `<source>`，执行 `git checkout <source>` 切回原分支。
   - 汇总输出每个 `<target>` 的结果：`target`、`source`、状态（`created` / `updated` / `skipped`）与 MR/PR 链接。

Targets: $ARGUMENTS
