# OMP Native Skill 安装机制调研

> 调研基线：2026-12-01；上游源码 `can1357/oh-my-pi@95575be8240a3903de1eb0e710924faf4b01d908`（package version `19.4.0`）。

## 结论

1. Project scope 的原生目标是 `<project>/.omp/skills/<skill-name>/SKILL.md`。
2. User scope 的原生目标是 active agent directory 下的 `skills/`。安装器应使用 `omp config path` 获取 active agent directory，而不是写死 `~/.omp/agent`。
3. ys-powers 应保留现有 Claude Code installer，并新增独立 OMP installer；两者读取同一 source tree，分别复制到各自 runtime 的原生目录。
4. 不采用 `.claude/skills` → `.omp/agent/skills` 软链接。它耦合两个 runtime 的生命周期，也绕过 OMP profile 与 agent-directory relocation。
5. `skills.customDirectories` 可直接引用外部 skill root，但会使运行时依赖 ys-powers checkout 的永久路径；默认安装采用复制。

## Native discovery

```text
skills/matt/engineering/*
skills/matt/productivity/*
skills/pstack/*
skills/local/*
            │ flatten by skill name
            ├──> <project>/.omp/skills/*
            └──> $(omp config path)/skills/*
```

OMP 只扫描 skill root 的直接子目录：`<root>/<name>/SKILL.md`。它不会递归发现 `skills/matt/engineering/<name>/SKILL.md`，因此 installer 必须保留现有 flatten 逻辑。

Project skills 会从 cwd 向 repository boundary 查找祖先目录中的 `.omp/skills/`。Project settings 不同：`.omp/config.yml` 只从 process cwd 读取，不沿祖先目录查找。本次 installer 只安装 skills，不写 project config。

来源：

- [OMP Skills documentation](https://omp.sh/docs/skills#install-a-skill)
- [`builtin.ts`](https://github.com/can1357/oh-my-pi/blob/95575be8240a3903de1eb0e710924faf4b01d908/packages/coding-agent/src/discovery/builtin.ts)
- [`helpers.ts`](https://github.com/can1357/oh-my-pi/blob/95575be8240a3903de1eb0e710924faf4b01d908/packages/coding-agent/src/discovery/helpers.ts)
- 本机 OMP 内置文档：`omp://skills.md`

## User scope 与 profiles

默认 active agent directory 是 `~/.omp/agent`，但以下机制会改变它：

- `omp --profile <name>`
- `OMP_PROFILE`（`PI_PROFILE` 为 compatibility fallback）
- default profile 下的 `PI_CODING_AGENT_DIR`

因此 global installer 的目标解析为：

```bash
omp config path
# named profile
omp --profile work config path
```

再追加 `/skills/`。Named profile 默认位于 `~/.omp/profiles/<name>/agent/`，且不继承 default profile。

来源：

- [OMP Settings documentation](https://omp.sh/docs/settings#files-and-scopes)
- [`dirs.ts`](https://github.com/can1357/oh-my-pi/blob/95575be8240a3903de1eb0e710924faf4b01d908/packages/utils/src/dirs.ts)
- 本机 OMP 内置文档：`omp://settings.md`、`omp://config-usage.md`

## `.claude/skills` compatibility 边界

当前源码读取 project `.claude/skills`，但不读取 user `~/.claude/skills`。Project compatibility provider 的 priority 低于 native `.omp` provider，因此 OMP 专用安装仍应使用 `.omp/skills`。

公开网页目前仍列出 user `~/.claude/skills`，与当前 OMP 内置文档和源码存在版本差异。本实现以当前 runtime 内置文档和 pinned source 为准。

来源：

- [`claude.ts`](https://github.com/can1357/oh-my-pi/blob/95575be8240a3903de1eb0e710924faf4b01d908/packages/coding-agent/src/discovery/claude.ts)
- [`skills.ts`](https://github.com/can1357/oh-my-pi/blob/95575be8240a3903de1eb0e710924faf4b01d908/packages/coding-agent/src/extensibility/skills.ts)
- 本机 OMP 内置文档：`omp://skills.md`

## 安装器契约

- `omp-local-install`：复制到 `<project>/.omp/skills/`。
- `omp-global-install`：通过 `omp config path` 定位 active profile，再复制到 `<agent-dir>/skills/`。
- 已有 `local-install` / `global-install`：行为保持不变，继续服务 Claude Code。
- OMP installer 不使用 Claude Code 的 `renames.json` 或 legacy target cleanup，只管理当前四个 source bucket 的同名 skills。
- 遇到 `.omp/skills` 根链接或 `<skill-name>` 链接时，installer 只删除链接本身，再创建独立目录副本；uninstall 绝不进入链接目标，broken links 也会删除。
- 安装后，已打开的 OMP session 运行 `/reload-plugins`；新 session 自动发现。
