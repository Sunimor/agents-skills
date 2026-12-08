# Personal Agent Skills & MCP

个人 Skill 和 MCP 配置源，维护于 [Sunimor/agents-skills](https://github.com/Sunimor/agents-skills)。从 DMIT 原有 agent-toolkit Git 配置源迁入，沿用已验证的 chezmoi 分发和 MCP 局部适配，GitHub 是后续维护入口。

## Skills

6 个 Skill、28 个文件的原始内容及 SHA-256 清单完整保留。源码位于 `home/dot_agents/skills/`；这是 chezmoi 的源目录命名，部署后为 `~/.agents/skills/`。每个技能仅保存一份源码，不另外复制到顶层 skills 目录。

| Skill | 用途 |
| --- | --- |
| [c-coding-style](home/dot_agents/skills/c-coding-style/SKILL.md) | 嵌入式 C 编码、评审与重构规范 |
| [doc-convert](home/dot_agents/skills/doc-convert/SKILL.md) | 文档读取、转换与转换稿清洗 |
| [embedded-c-coding-standard](home/dot_agents/skills/embedded-c-coding-standard/SKILL.md) | 嵌入式 C 开发规范 |
| [mineru](home/dot_agents/skills/mineru/SKILL.md) | MinerU 文档解析工作流 |
| [param-excel](home/dot_agents/skills/param-excel/SKILL.md) | 参数计算 Excel 工作簿 |
| [tech-doc](home/dot_agents/skills/tech-doc/SKILL.md) | 工程技术文档编写与审查 |

来源见 [THIRD_PARTY.md](THIRD_PARTY.md)，逐文件校验见 [registry/skills.lock.json](registry/skills.lock.json)。未知上游版本或许可证保持原记录，不补造结论。

## MCP

唯一配置定义在 [registry/mcp.json](registry/mcp.json)，设备启用绑定在 [devices/](devices/)。

| MCP | 管理方式 |
| --- | --- |
| siglent-sds | 当前 Mac 的 Codex；仪器服务在本机运行 |
| siglent-spd3303 | 当前 Mac 的 Codex；设备变量提供仪器地址 |
| grep | Claude 的 ~/tmp 项目；连接远程服务 |
| matlab | Windows 配置已登记，保持禁用，未实机验证 |
| computer-use、node_repl | 仅登记，由 Codex 应用维护，同步器不写入 |

仓库保存连接定义和已有运行环境的版本记录，不包含 MCP 服务源码或虚拟环境。新设备需另外安装运行环境，不能直接套用当前 Mac 的仪器地址和路径。详见 [MCP 说明](mcp/README.md)。

## 使用 CC Switch 安装 Skills

在 Skills → 仓库管理中添加：

| 字段 | 值 |
| --- | --- |
| 仓库 | https://github.com/Sunimor/agents-skills |
| 分支 | main |
| 技能路径 | home/dot_agents/skills |

刷新后选择所需技能和目标应用安装。此前骨架文档中的 skills 路径已替换为真实源码路径。

**当前 Mac 已由 chezmoi 分发这 6 个技能**，不同时通过 CC Switch 安装或更新同名技能。其他设备可选择 CC Switch 安装，或配置独立设备记录后使用 chezmoi，同一安装目录只由一套工具负责。CC Switch 下载当前公开仓库不需要 SSH 私钥，Git 推送仍使用自己的 SSH 权限。

## 本机维护与同步

新 GitHub 工作副本为 `~/agents-skills`。Mac 的 chezmoi 源和每小时自动化暂未切换：迁移前发现 Gemini/DSH 的 8 个链接改回了 CC Switch 目录，4 个旧链接已删除，旧源的 chezmoi verify 已不通过。等待用户确认是否恢复 Git 定义，避免覆盖当前选择。

确认接管后，chezmoi 的 sourceDir 和原有每小时任务应改用新工作副本，入口为：

```bash
cd ~/agents-skills
/opt/homebrew/bin/uv run --locked python -m scripts.auto_sync
```

新入口通过公开 HTTPS 拉取 GitHub，不再指定旧 DMIT 私有 Git 的 SSH 配置。保持脏工作区、分叉、Skill/MCP 漂移检查；候选版本验证后才快进并应用。失败保留非零状态，不自动 stash、提交、推送或强制覆盖。

结果仍写入 `~/.local/state/agent-toolkit/auto-sync-last.json`，MCP 所有权状态保留原位置，继续识别已有受管配置。Provider、登录态、应用集成 MCP 和旧 WebDAV 快照不进入 Git；不要用旧快照整体恢复当前 Mac。

日常编辑技能源码、registry/mcp.json 或设备记录，完成检查后发布：

```bash
cd ~/agents-skills
uv run --locked python scripts/validate.py
# 单元测试需设置 60 秒总超时
uv run --locked python -m unittest discover -s tests -v
git diff --check
git diff
git add <已审核文件>
git commit -m '说明配置变化'
git push origin main
```

修改 Skill 内容时需同时更新 registry/skills.lock.json 中对应逐文件和汇总哈希；validate.py 只检查，不自动改写。MCP 应用前运行 `uv run --locked python scripts/mcp_sync.py diff --device mac-current`。只修改适配器负责的条目，本地冲突会报错。

## DMIT 与其他设备

DMIT 新工作副本为 `/var/lib/agent-toolkit/agents-skills`，从 GitHub 读取；保留 server profile，未绑定 Mac 设备，因此不会启动 Mac 仪器服务或写入 Mac 路径。服务器 CC Switch Web 仍独立管理自己的配置，网页编辑不会自动提交到 GitHub。

DMIT 旧私有仓库和旧工作副本保留作回滚材料；Mac 旧源仍保留，待确认后切换。基线与回滚说明见 [docs/migration.md](docs/migration.md)。目前仅当前 Mac 的分发经过实机验证，新增 Windows/Linux 客户端需要独立审核设备配置。
