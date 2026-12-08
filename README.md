# Personal Agent Skills

个人维护的 Agent Skills 仓库，由 GitHub 保存源码，通过 CC Switch 按需安装到各应用。

## 当前内容

当前尚未收录 Skill。2026-12-08 通过 SSH 只读核对服务器 CC Switch Web：已安装记录为 0，技能目录为空；网页中的技能仓库列表代表发现来源，并不代表已经安装。

本仓库不包含本机原有 agent-toolkit 的技能快照，也不接管其自动同步。不要让两套管理工具同时更新同一个已安装 Skill；需要切换时，先明确移交其管理归属。

## 仓库结构

```text
agents-skills/
├── README.md
├── THIRD_PARTY.md
├── skills/                # CC Switch 扫描路径
│   └── <skill-name>/      # 收录后，每个技能占一个目录
│       ├── SKILL.md
│       ├── references/    # 可选：参考材料
│       ├── scripts/       # 可选：配套程序
│       └── assets/        # 可选：模板或其他资源
└── mcp/
    └── README.md          # MCP 配置模板的维护约定
```

## 接入 CC Switch

在 Skills 页打开「仓库管理」，添加：

| 字段 | 值 |
| --- | --- |
| 仓库 URL | `https://github.com/Sunimor/agents-skills` |
| 分支 | `main` |
| 技能路径 | `skills` |

刷新仓库后，选择目标应用并安装。当前没有收录技能，所以发现数量应为 0。

Git 命令行使用 SSH 地址 `git@github.com:Sunimor/agents-skills.git`；CC Switch 的仓库输入框使用上面的 HTTPS 地址。本仓库当前为公开仓库，CC Switch 下载无需本机 SSH 私钥。若以后改为私有，应在 CC Switch 中配置仓库访问凭据，SSH 能克隆并不代表应用的 HTTP 下载自动获得授权。

## 收录与修改

1. 从原站点或上游仓库取得完整的技能目录。将 `SKILL.md` 与其依赖的脚本、参考文件一起放到 `skills/<skill-name>/`，不要只在 README 添加外链。
2. 第三方内容先确认复制和分发许可，保留许可证、版权及必要署名，在 [THIRD_PARTY.md](THIRD_PARTY.md) 记录来源、上游版本和本地修改。
3. 每个 `SKILL.md` 使用 YAML frontmatter，至少包含 `name` 和 `description`；目录名和名称采用稳定的、小写连字符形式。检查相对链接、命令依赖及特定设备路径。
4. 验证技能能在目标应用完成对应任务，检查改动中没有密钥、凭据、私人文件或无意公开的信息，然后提交并推送。
5. 在 CC Switch 刷新仓库；新技能选择安装，已有技能检查更新并应用。源码修改在 Git 工作副本中完成。

```bash
git clone git@github.com:Sunimor/agents-skills.git
cd agents-skills
# 编辑并验证 skills/<skill-name>/ 中的文件
git diff --check
git diff
git add skills/<skill-name> THIRD_PARTY.md
git commit -m 'Update <skill-name>'
git push origin main
```

原站点网页中的编辑不会自动提交到本仓库，GitHub 更新也不会自动部署到已经安装技能的设备；由各设备在 CC Switch 中检查更新并应用。

## MCP

MCP 配置模板可以放进 [mcp/](mcp/README.md) 一起版本管理，但通过 CC Switch 的 MCP 页面单独导入。安装 Skill 不会自动安装 MCP 程序、配置凭据或部署服务。

## 参考

- [ComposioHQ/awesome-claude-skills](https://github.com/ComposioHQ/awesome-claude-skills)：参考多技能目录和分类索引的组织方式，本仓库未复制其技能。
- [CC Switch Skills 管理](https://github.com/farion1231/cc-switch/blob/main/docs/user-manual/zh/3-extensions/3.3-skills.md)
- [CC Switch MCP 管理](https://github.com/farion1231/cc-switch/blob/main/docs/user-manual/zh/3-extensions/3.1-mcp.md)
