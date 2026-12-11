# CLAUDE.md

`ys-powers` 是一套以 Matt Pocock skills 为基础的本地 coding workflow。

## 目录

- `skills/` — 按来源组织的 active skills
- `install/` — 本地与全局安装器
- `docs/` — 当前配置、使用说明和历史记录
- `refer/` — 只读的上游参考仓库

当前使用的 skill source 只有：

```text
skills/matt/engineering/
skills/matt/productivity/
skills/pstack/
skills/local/
```

`deprecated/`、`in-progress/`、`misc/` 不属于当前使用范围。不要为了保持旧目录形状重新加入它们。

## 保持 Matt 的边界

除下述 ownership cutover 和本地扩展外，保持 `skills/matt/` 下 Matt 原始 skill 的分包、frontmatter、Prompt、调用策略和每个 skill 的 `agents/openai.yaml`。不要在 source tree 中平铺、重命名或重新实现 Matt 的 skill。

来源边界：

- `skills/matt/`：只放 Matt upstream skills；同步时同时更新 `skills/matt/README.md` 的 pinned commit；
- `skills/pstack/`：只放 Cursor pstack 的独立引入或本地改编，并保留 attribution；
- `skills/local/`：本仓库直接维护的 skill。

本地允许的差异包括安装器、local manifest、上游同步记录、中文解释文档与必要的 runtime 适配。

当前 ownership cutover：`/teach` 归 `skills/pstack/teach/`；active source 不包含 Matt `productivity/teach/`，`ask-matt` 中对应的旧路由也已删除。Matt 原版只保留在 `refer/mattpocock-skills/`，同步时不要恢复到 active source。

当前本地扩展：`skills/matt/engineering/setup-matt-pocock-skills/SKILL.md` 保留可选的中文技术文档写作规则。同步上游时保留该能力及其在 `CLAUDE.md`、`README.md` 中的说明。

不要修改 `refer/` 下的上游参考内容，也不要为 OMP 和 Claude 维护两套 Prompt 流程。

## 本地技能维护

新建或修改 skill 前，先读仓库中同类的 Matt 或其他上游 skill，核对它的 frontmatter、调用方式和工作流，再沿用适用的设计。不要为了让一个 skill 调用另一个而顺手改被调用方的描述或触发设置。

跨 skill 按名称使用运行时提供的机制；OMP 用 `skill://<name>` 加载，不用同级 `SKILL.md` 路径模拟调用或注入 `$ARGUMENTS`。在 OMP 中，`disable-model-invocation: true` 隐藏模型默认发现入口，不影响用户手动调用或按名称加载；不要把它当作权限开关。其他运行时见[调用语义](docs/pstack/invocation-semantics.md)。验证实际加载，不把安装成功当成调用成功。

## 安装

```bash
# OMP native
make omp-local-install
make omp-local-install project-dir=/path/to/project
make omp-global-install

# Claude Code compatibility
make local-install
make local-install project-dir=/path/to/project
make global-install
```

安装器读取当前四个 source bucket，并按 runtime 扁平安装：OMP project scope 使用 `.omp/skills/<skill-name>/`，global scope 使用所有 profiles 共享的 `~/.agents/skills/<skill-name>/`；Claude Code 使用 `.claude/skills/<skill-name>/`。两套 Prompt source 保持统一，不通过软链接桥接 runtime。安装器不自动安装或创建 `AGENTS.md`、`CLAUDE.md`、`docs/agents/` 或 `rules/`；这些项目级文件由 `setup-matt-pocock-skills` 在目标项目内按选择生成。

`make global-install` 继续更新 `~/.claude/` 并清理已登记的 Claude Code 旧目标；`make omp-global-install` 更新 `~/.agents/skills/`，成功后清理 active profile 的旧 skills 副本。`APPEND_SYSTEM.md` 仍通过 `omp config path` 安装到 active profile，遵循 `OMP_PROFILE` 与 `PI_CODING_AGENT_DIR`。涉及用户全局环境时，先确认目标范围。

## 核心 workflow

```text
grill-with-docs → to-spec → to-tickets → implement → code-review
```

复杂并行实现可以把 `implement` 换成 `implement-spec`。这只是推荐链路，不是自动流水线；每一步结束后由用户或 agent 根据产物决定是否继续调用下一个 skill。`grill-with-docs` 不会自动调用 `to-spec`。

## 项目级配置

第一次在项目中使用 Matt engineering skills 时调用 `setup-matt-pocock-skills`。它按顺序处理：

1. 可选的中文技术文档写作规则；
2. issue tracker；
3. 安装了 `triage` 时的 triage labels；
4. domain docs 布局。

当前项目级配置在 `docs/agents/`。如果启用文档语言规则，新写或新修改的项目技术文档以中文为主；technical terms、domain 定义、code identifiers、file paths、commands 和配置值保留 English。历史文档不翻译、不重写。

## 历史版本

- `1.0.0`：旧版 ys-powers。
- `matt-powers-baseline`：Matt workflow 切换基线。
- `2.0.0`：Matt-first workflow 的正式 release，待当前实现和文档验证完成后创建。
