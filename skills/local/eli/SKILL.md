---
name: eli
description: Create a self-contained visual HTML explainer for engineers new to a project. Use when a skill hands off findings for visualization or the user explicitly asks for an illustrated technical explanation.
argument-hint: "[topic]"
---

# eli

用一个自包含 HTML，向懂技术但对当前项目毫无上下文的工程师解释这个主题。目标是建立理解，不是换一种形式复述原材料。以图为主，配简短文字。复杂的地方拆开画，不为简化图而省掉必要细节。不用比喻。

- 先建立具体心智模型：用一个具体例子或核心问题切入，先讲清整体，再展开细节；新术语先解释，再用它解释其他概念。
- 主动取舍：围绕理解主线重新组织内容，按理解需要安排顺序与详略；保留必要细节，不受原材料结构限制。
- 让文字有层次：用标题、分段、留白和必要的强调区分结论、机制与例外；先呈现要点，再就近解释细节。每段只讲一件事，避免连续大段文字，也不靠删掉关键细节换取简短。
- 让图承担解释工作：用图形表达关系、流程和状态变化，一张图承担一个解释任务；文字保持精简，不把段落装进图框。

- 代码：讲清真实的执行逻辑，包括影响结果的分支和状态变化。中文伪代码按需使用。
- 架构：讲清系统解决什么问题、各部分负责什么、如何协作。
- 文档：讲清核心概念、决策及其约束。

主题横跨多类时，自然合讲，不必分章。

将 HTML 写入 `${TMPDIR:-/tmp}/.eli/`，回复实际文件路径。

Topic: $ARGUMENTS
