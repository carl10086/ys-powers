---
name: sync-matt
description: 检查并同步 Matt Pocock skills 上游更新，保护本地例外并执行文件 hash 级精确校验。
argument-hint: "[target-ref]"
disable-model-invocation: true
---

1. **查基线与上游差异（只读）**
   - 读 `skills/matt/README.md` 与 `CLAUDE.md` 的 Matt 边界规则，获取上游仓库、pinned commit、同步目录范围与已知本地例外；保持 `refer/` 只读。
   - 解析 `$ARGUMENTS` 为 `<target-ref>`（为空则取 `main`）。用 `gh api` 解析完整 `<target-sha>` 并拉取 `<pinned>...<target-sha>` 的 commits 与文件 diff。
   - 按三类汇报结果：
     - **待同步**：位于已收录上游目录且值得同步的文件，简要说明每项改动价值。
     - **涉及本地例外**：触及已知本地例外文件（如 `setup-matt-pocock-skills/SKILL.md`、`ask-matt/SKILL.md`）的改动与冲突点。
     - **无需同步**：上游 `docs/`、`.changeset/`、已排除目录及已 revert 的提交。

2. **门禁确认**
   - 若无待同步改动，汇报最新状态并结束。
   - 否则列出待同步清单与本地例外处理方案，等待用户确认同步范围后再进入下一步。

3. **切分支并同步**
   - 从当前主干切出 `chore/sync-matt-skills-<short-sha>`；用 `shasum -a 256` 记录本次不修改的本地例外文件基线哈希。
   - 普通文件直接同步为上游 `<target-sha>` 原始内容；若上游改动命中本地例外文件，仅合并无关 hunk 并保留本地定制，展示 diff 等用户确认。
   - 在同一批次更新 `skills/matt/README.md` 的 pinned commit 与已知未同步说明。

4. **Hash 精确校验、单测与提交**
   - 运行校验脚本，确保退出码为 `0`：
     ```bash
     uv run --python 3.12 python skills/local/sync-matt/verify.py \
       --ref <target-sha> \
       --synced <relpath> ... \
       --protected <relpath>=<baseline-sha256> ...
     ```
     验收口径：所有非例外同步文件与上游 SHA-256 逐字节一致；全目录 `git hash-object`（blob SHA-1）差异仅限已记录的本地例外；未改动的受保护文件基线 SHA-256 不变。
   - 运行 `uv run --python 3.12 python -m unittest discover -s tests -v`，要求全部通过。
   - 仅 stage 本次同步涉及的文件并提交（保持工作区其他未跟踪文件与本机全局 runtime 目录不变）。
   - 输出哈希校验摘要与 commit SHA，提示可按需继续执行 `/code-review` 或 `/mr main`。

Target ref: $ARGUMENTS
