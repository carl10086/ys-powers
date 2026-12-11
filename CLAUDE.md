# CLAUDE.md

`ys-powers` 是一套以 Matt Pocock skills 为基础的本地 coding workflow。

## Skill 来源

新增或调整 active source 时，以安装器的 [`DIRECTORIES`](install/lib/config.py) 为准；不要恢复 `deprecated/`、`in-progress/`、`misc/`。`refer/` 只作上游参考，不修改。

## 保持 Matt 的边界

除已记录的例外外，保留 Matt skills 的原始分包、frontmatter、Prompt、调用策略和每个 skill 的 `agents/openai.yaml`。在 source tree 中保持原目录与命名，不平铺或重新实现。

来源边界：

- `skills/matt/`：只放 Matt upstream skills；
- `skills/pstack/`：只放 Cursor pstack 的独立引入或本地改编，并保留 attribution；
- `skills/local/`：本仓库直接维护的 skill。

本地适配限于安装器、local manifest、上游同步记录、中文解释文档与必要的 runtime 适配。OMP 与 Claude Code 共用一套 Prompt，不通过软链接桥接 runtime。

同步 Matt upstream 前，读 [`skills/matt/README.md`](skills/matt/README.md)，在同一 PR 更新 skill 文件与 pinned commit。保留两个例外：`/teach` 归 pstack，不恢复 Matt 版或 `ask-matt` 旧路由；`setup-matt-pocock-skills` 保留可选中文技术文档规则及其在本文件和 [README](README.md#2-每个项目只需-setup-一次) 中的说明。

## 本地技能维护

新建或修改 skill 前，先读仓库中同类的 Matt 或其他上游 skill，核对它的 frontmatter、调用方式和工作流，再沿用适用的设计。不要为了让一个 skill 调用另一个而顺手改被调用方的描述或触发设置。

跨 skill 按名称使用 runtime 的调用机制。OMP 用 `skill://<name>` 加载，不用同级 `SKILL.md` 路径模拟调用或注入 `$ARGUMENTS`。核对 `disable-model-invocation` 或适配跨 runtime 调用时，先读[调用语义](docs/pstack/invocation-semantics.md)；OMP 中该字段不是权限开关。验证实际加载，不把安装成功当成调用成功。

## 安装

安装、更新或卸载前，查 [README 安装说明](README.md#1-安装-skills)和 [Makefile 的 `help`](Makefile#L8)。涉及用户全局环境时，先确认目标范围；涉及 OMP profile 时，查 [active profile 如何影响 append prompt 和旧副本清理](docs/omp/omp-native-install-research.md#profiles-与-append-prompt)。

安装器只部署 runtime 能力；`AGENTS.md`、`CLAUDE.md`、`docs/agents/` 和 `rules/` 等项目级文件由 setup 在目标项目内按选择生成。

## Workflow

按当前产物选择下一个 skill，参见 [README 主流程](README.md#主流程)和[场景导航](README.md#场景导航)；这些是选择菜单，不是自动调用链。

## 项目级配置

在目标项目首次使用 Matt engineering skills 前，先运行 `setup-matt-pocock-skills`；配置顺序和分支见 [setup 流程](skills/matt/engineering/setup-matt-pocock-skills/SKILL.md#process)。本仓库当前项目级配置在 [`docs/agents/`](docs/agents/)。

启用中文技术文档规则后，新写或修改的项目技术文档以中文为主，保留 English technical terms、domain 定义、code identifiers、file paths、commands 和配置值；不为统一语言而翻译或重写历史文档。
