---
name: eli5
description: 用简单的语言、具体的儿童类比、大图和少量文字，在自包含 HTML 中向完全外行解释一个主题。仅限手动调用：/eli5 [topic]。
argument-hint: "[topic]"
disable-model-invocation: true
---

# eli5

向对这个主题一无所知的人解释，使用自包含 HTML，大图加少量文字。

将 HTML 写入系统临时目录下的 `.eli5/` 子目录（macOS/Linux 为 `$TMPDIR/.eli5/`，`TMPDIR` 未设置时为 `/tmp/.eli5/`）。写成真实文件，并回复其实际路径。

Topic: $ARGUMENTS
