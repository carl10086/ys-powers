# ys-powers

`ys-powers` 为 coding agent 提供一套以 Matt Pocock skills 为基础、由用户掌控的本地 workflow。

## 2.0.0：以 Matt 为核心的 workflow

当前 release 是 `2.0.0` Matt-first workflow：保留 Matt 的 skill 内容、frontmatter、调用策略和 `agents/openai.yaml`，并按来源隔离 Matt、pstack 与 local skills。

### Skill 分层

```mermaid
flowchart LR
    U[用户入口<br/>grill-with-docs<br/>to-spec / to-tickets] --> E[按需工程能力<br/>implement / implement-spec<br/>code-review / interrogate]
    E --> S[辅助能力<br/>productivity / eli]
```

- **用户入口**：从问题澄清、spec 到 tickets，形成可执行的任务上下文。
- **按需工程能力**：根据当前产物选择实现、复杂 ticket 实现、code review 或对抗式行为验证。
- **辅助能力**：提供上下文、沟通、文档与本地 HTML 解释能力。

以上是能力分层，不是自动调用链；每一步都由用户或 agent 根据当前产物决定是否继续。
当前 source tree 按来源组织；Claude Code installer 扁平复制到 `.claude/skills/<skill-name>/`，OMP installer 直接复制到原生 `.omp/skills/<skill-name>/`：

- `skills/matt/engineering`：Matt engineering skills。
- `skills/matt/productivity`：Matt productivity skills。
- `skills/pstack`：从 Cursor pstack 独立引入或改编的 skills。
- `skills/local`：ys-powers 直接维护的 skills。

不同来源出现同名 skill 时，installer 会在复制前失败，不按目录顺序静默覆盖。各来源的 upstream、pinned commit 与同步边界记录在对应目录的 `README.md`。

### 阅读顺序

1. 先看上面的 Skill 分层，确认任务处于哪一层。
2. 从用户入口开始，按当前产物选择下一个 skill。
3. 需要工程处理时，再进入按需工程能力；辅助能力按需要补充。

### 主流程

```text
grill-with-docs → to-spec → to-tickets → implement → code-review
```

复杂 ticket 可将 `implement` 替换为 `implement-spec`。这两条路径都需要显式选择，不会自动触发下一个 skill。

### 推荐审查流程

```mermaid
flowchart LR
    A[实现完成] --> B[code-review<br/>检查规范、spec、设计和维护性]
    B --> C[修复 code-review findings]
    C --> D{是否为关键行为、<br/>复杂状态或高风险变更？}
    D -->|否| E[完成审查]
    D -->|是，手动调用| F[interrogate<br/>运行 adversaries 和 repro]
    F --> G[只保留独立复现的行为问题]
```

先运行 `code-review` 并处理其 findings，再决定是否手动运行 `interrogate`。普通、低风险改动通常只需要 `code-review`；关键逻辑、复杂状态、高风险变更或合并前需要更强行为证据时，再运行 `interrogate`。两者保持独立，`code-review` 不会自动调用 `interrogate`。

### 场景导航

根据当前已有的产物或遇到的问题选择下一个 skill；这些图是选择菜单，不是自动调用链。

#### 普通功能

```mermaid
flowchart LR
    A[功能需求] --> B[grill-with-docs<br/>澄清术语和约束]
    B --> C{是否需要书面 spec？}
    C -->|需要，手动调用| D[to-spec]
    C -->|不需要| E{是否已有可执行 tickets？}
    D --> E
    E -->|有，手动调用| F[to-tickets]
    E -->|已有 tickets| G[implement]
    F --> G
    G --> H[code-review]
```

`grill-with-docs` 只负责澄清想法并记录决策，**不会**自动调用 `to-spec`；当当前结果需要 spec 时再手动调用 `to-spec`，当 spec 需要转成可执行工作时再手动调用 `to-tickets`。

#### 多 ticket 实现

```mermaid
flowchart LR
    A[多个相关 tickets<br/>或较大的实现任务] --> B{是否需要统一的<br/>实现计划？}
    B -->|需要，手动调用| C[implement-spec]
    B -->|不需要| D[implement]
    C --> E[实现 tickets]
    D --> E
    E --> F[code-review]
```

`implement-spec` 用于协调多个 tickets，是一个明确的手动选择；`to-tickets` 或 `grill-with-docs` 都不会自动调用它。

#### 按需分支

```mermaid
flowchart TD
    A[当前情况] --> B{什么阻碍了进展？}
    B -->|目标太大或不清晰| C[wayfinder<br/>把决策拆成 tickets]
    B -->|答案依赖外部资料| D[research<br/>收集带引用的证据]
    B -->|设计或行为不确定| E[prototype<br/>验证方案]
    B -->|现有行为出错| F[diagnosing-bugs<br/>复现并缩小范围]
    C --> H[带着新产物回到主流程]
    D --> H
    E --> H
    F --> H
```

这些分支只在对应场景出现时手动调用。它们会产出证据、prototype 或 bug diagnosis，再带回主流程；不会静默触发其他 skill。

## 快速开始

### 1. 安装 skills

OMP 是主力 runtime 时，项目 skills 安装到 OMP 原生目录，全局 skills 安装到 OMP 支持的 Agents 共享目录，不需要从 `.claude/skills/` 建立软链接：

```bash
# 当前项目：./.omp/skills/
make omp-local-install

# 指定项目：<project-dir>/.omp/skills/
make omp-local-install project-dir=/path/to/project

# 全局：~/.agents/skills/（所有 OMP profiles 共享）
make omp-global-install
# APPEND_SYSTEM.md 和旧 skills 清理使用 work profile
OMP_PROFILE=work make omp-global-install
```

现有 Claude Code 安装流程保持不变：

```bash
make local-install
make local-install project-dir=/path/to/project
make global-install
```

两组命令读取相同的 source buckets，但分别维护各自 runtime 的目标目录。OMP global install 或 update 成功写入 `~/.agents/skills/` 后，会清理 active profile 的旧 `skills/` 副本；`APPEND_SYSTEM.md` 仍由 `omp config path` 定位到 active profile。`project-dir` 是 Make 变量，不要把它作为位置参数传入。安装后重开 OMP session 以刷新 skills。

### 2. 每个项目只需 setup 一次

在目标项目中先执行一次 `setup-matt-pocock-skills`，然后再使用 engineering skills。它会配置各个 skill 共享的项目上下文。

setup 流程可以选择启用文档语言规则：新写或修改的技术文档以中文为主，同时保留 English technical terms、domain names、code identifiers、file paths、commands 和 configuration values。已有文档不会被重写。

完成 setup 后，根据上面的 workflow 图，按照当前已有的产物或遇到的问题选择 skill。图示是选择菜单，不是自动调用链。
