# DMIT 配置源迁移至 GitHub

2026-12-08，将此前保存在 DMIT 私有 Git 配置源的 Skill、MCP、设备绑定和同步代码迁入 Sunimor/agents-skills。旧仓库历史未公开导入，仅复制已核对的当前受管文件。

## 基线

- 旧私有裸仓库 main 与 Mac 工作副本：3fadec667ffba3a7c5bf8912a2f3fae498aef151。
- DMIT 旧工作副本：1f6f24b6a6ef1234af62f10c46e49b49f72cfa3a。它未拉取后续自动同步代码，但技能、MCP 和设备配置与 Mac 相同，因此同步代码采用较新的已验证 Mac 版本。
- registry/skills.lock.json SHA-256：9734e7f611119f5884549d6ab69e220fcc899f519083dd41f1ee87d99422cedb。
- registry/mcp.json SHA-256：ed80b82c1e3fa08f828ccb592e4760cc61546990202c05d71186ca1266cc93a7。
- devices/mac-current.json SHA-256：4b3dd802d8cde6dcbb797b347fb64f45baae62a23f325e8356a0f9091d74f4b2。
- Skill 内容：6 个 Skill、28 个文件，通过原有逐文件及汇总哈希核对。

## 切换范围

Mac 的新工作副本为 ~/agents-skills，GitHub HTTPS 用于读取，SSH 用于推送。同步代码已移除旧 DMIT SSH 配置的强制注入。chezmoi 源及每小时同步任务尚未切换：发现 8 个 Gemini/DSH 链接已改回 CC Switch 目录，4 个旧链接被删除，旧源的 chezmoi verify 失败。先保留现场，等待用户确认是否恢复 Git 定义。

DMIT 的 chezmoi 源切换到 /var/lib/agent-toolkit/agents-skills，工作副本从 GitHub HTTPS 读取。未修改 CC Switch Web 的 Provider、数据库或登录凭据，未启用服务器的 Mac 设备绑定。

DMIT 的 /var/lib/agent-toolkit/source 和 /srv/agent-toolkit.git 保留为回滚材料，服务器不再使用旧源。Mac 的 ~/agent-toolkit 和旧自动同步入口暂时保留，等待链接冲突处理决定。旧只读 SSH 凭据保留在本机，GitHub HTTPS 拉取不使用它。

## 回滚

本次本机配置备份在 ~/host-credentials/agents-skills-migration-20261208/，不进入 Git。DMIT 源设置备份在 /var/backups/agent-toolkit/agents-skills-migration-20261208/。

回滚源位置时，将 Mac 和 DMIT 的 chezmoi 设置恢复到备份，通过 Codex 自动化工具将既有同步任务入口恢复到旧 Mac 路径，再验证 chezmoi verify 和 MCP 检查。不要让新旧入口同时运行，也不要用备份覆盖运行中的 CC Switch 数据库。

日常内容回滚使用 git revert，推送后按当前同步流程验证并应用。
