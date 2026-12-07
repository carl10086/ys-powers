# OMP Skill 安装机制调研

> 初始调研基线：2026-12-01，OMP 19.4.0。当前安装契约已按 OMP 19.4.8 的 Agents provider 复核。

## 结论

1. Project scope 使用 `<project>/.omp/skills/<skill-name>/SKILL.md`。
2. Global scope 使用 `~/.agents/skills/<skill-name>/SKILL.md`，由所有 OMP profiles 共享，不再复制到 active profile。
3. `APPEND_SYSTEM.md` 仍属于 active OMP profile，通过 `omp config path` 定位，与全局 skills 目录相互独立。
4. Claude Code installer 保持独立；不通过 `.claude/skills` 与 OMP 之间的软链接桥接 runtime。
5. 默认安装复制 skill 正文，不依赖 `skills.customDirectories` 或 ys-powers checkout 的永久路径。

## Skill discovery

```text
skills/matt/engineering/*
skills/matt/productivity/*
skills/pstack/*
skills/local/*
            │ flatten by skill name
            ├──> <project>/.omp/skills/*
            └──> ~/.agents/skills/*
```

OMP 只扫描 skill root 的直接子目录：`<root>/<name>/SKILL.md`。它不会递归发现 `skills/matt/engineering/<name>/SKILL.md`，因此 installer 必须保留 flatten 逻辑。

Project `.omp/skills/` 与 project/user `.agents/skills/` 都是内置发现来源。Agents provider 分别由 `skills.enableAgentsProject` 和 `skills.enableAgentsUser` 控制，默认开启，不需要配置 `customDirectories`。新 session 自动发现；安装后重开 session 即可刷新。

来源：

- [OMP Skills documentation](https://omp.sh/docs/skills)
- 本机 OMP 19.4.8 内置文档：`omp://skills.md`
- 本机 `omp skill list --json` 对 `agents:user`、`agents:project` 的发现验证

## Profiles 与 append prompt

默认 active agent directory 是 `~/.omp/agent`，但以下机制会改变它：

- `omp --profile <name>`
- `OMP_PROFILE`（`PI_PROFILE` 为 compatibility fallback）
- default profile 下的 `PI_CODING_AGENT_DIR`

Global skills 固定使用 `~/.agents/skills/`，不随 profile 改变。以下操作仍使用 active agent directory：

- 同步或删除 `APPEND_SYSTEM.md`；
- 清理旧版本安装在 `<agent-dir>/skills/` 的 ys-powers skills。

```bash
omp config path
omp --profile work config path
```

Named profile 默认位于 `~/.omp/profiles/<name>/agent/`，且不继承 default profile。

来源：

- [OMP Settings documentation](https://omp.sh/docs/settings#files-and-scopes)
- 本机 OMP 内置文档：`omp://settings.md`、`omp://config-usage.md`、`omp://system-prompt-customization.md`

## `.claude/skills` compatibility 边界

OMP 可以读取 project `.claude/skills`，但不读取 user `~/.claude/skills`。当前 ys-powers 配置关闭了 project Claude skills provider；OMP project 使用 `.omp/skills`，global 使用 `.agents/skills`，不依赖 Claude compatibility provider。

来源：

- 本机 OMP 内置文档：`omp://skills.md`

## 安装器契约

- `omp-local-install`：复制到 `<project>/.omp/skills/`。
- `omp-global-install`：复制到 `~/.agents/skills/`；成功后清理 active profile 中同一批 ys-powers skills。
- `omp-update-global`：使用相同目标，并在更新成功后清理旧副本。
- `omp-uninstall-global`：同时清理 `~/.agents/skills/` 与 active profile 旧位置的 ys-powers skills。
- 清理只处理四个 source bucket 的同名 skills，保留其他 skills、`.skill-lock.json`、rules、commands 和用户配置。
- 已有 `local-install` / `global-install`：行为保持不变，继续服务 Claude Code。
- 遇到 legacy `.omp/skills` 根链接时只删除链接本身，绝不进入链接目标；per-skill 链接和 broken links 也只删除链接。
- 安装或更新后重开 OMP session 以刷新 skills。
