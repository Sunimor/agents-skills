# MCP 配置维护

实际定义集中在 [registry/mcp.json](../registry/mcp.json)，本目录不维护第二份配置模板。

- devices/mac-current.json 保存当前 Mac 的启用范围、目标配置和设备变量。
- scripts/mcp_sync.py 只适配声明的 Codex/Claude MCP 条目，并验证非受管配置语义保持一致。
- siglent-sds、siglent-spd3303 在当前 Mac 运行，迁移 Git 配置不代表迁移运行环境。
- grep 只绑定当前 Mac 的 Claude ~/tmp 项目。
- MATLAB 保持禁用；computer-use 和 node_repl 保持应用管理。

注册表中的 ${HOME}、设备变量和 ${ENV:VARIABLE_NAME} 由本仓库适配器展开，不能把自定义注册表直接粘贴为 CC Switch 原生 MCP 配置。另一台设备使用 CC Switch 管理时，应先转换为该设备的原生 JSON/TOML，核对路径、依赖和认证后单独导入。同一 MCP 条目不同时交由 CC Switch 与适配器更新。

新增工具时维护唯一注册表、设备绑定、运行环境说明和验证证据。不提交密钥或整个 Agent 配置文件。
