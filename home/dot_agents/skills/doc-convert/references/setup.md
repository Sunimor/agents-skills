# 安装与配置

## 1 安装检查

要求 MinerU `>=4.0,<5`，Python `>=3.11,<3.15`（推荐 3.12）。使用任何流程前先检查：

```bash
command -v mineru
mineru version --json     # 失败时试 mineru --version
```

- 未安装：按 §2 安装。
- 版本不符或无法确定：告诉用户检测到的版本并先征得同意再升级；用户拒绝则停止，不凭假设继续。

## 2 安装（按顺序选第一个可用的工具）

| 条件 | 命令 |
|---|---|
| 有 `uv`（首选） | `uv tool install --python 3.12 "mineru>=4.0,<5"`；先用 `uv python find 3.11…3.14` 找可用解释器，都没有则 `uv python install 3.12` |
| 无 uv、有 `pipx` | 先 `pipx environment --value PIPX_DEFAULT_PYTHON` 并检查其版本；满足要求则 `pipx install "mineru>=4.0,<5"`；不满足则 `pipx install --python python3.12 ...`；没有合格解释器时，征得同意后加 `--python 3.12 --fetch-python=missing` |
| 只有全局 `pip` | 先确认该 pip 对应的 Python 版本，并征得用户同意后 `pip install "mineru>=4.0,<5"` |
| 都没有 | 建议用户先安装 `uv` |

安装后用 `mineru --help` 验证。

## 3 升级

1. 先判断可执行文件的归属：`uv tool list` → `pipx list --short` → 否则找到所在的 Python 环境。不用无关的 `pip`，不装第二份。归属不明、存在多份安装、源码或 editable 安装时，问用户，不自行升级。
2. 原地升级或重装前停服务；Windows 上确认 `running=false` 再改环境：
   ```bash
   mineru server stop
   mineru server status --json
   ```
3. 用户同意后用对应命令升级，再次检查版本：
   ```bash
   uv tool upgrade "mineru>=4.0,<5"
   pipx upgrade "mineru>=4.0,<5"
   "<环境python>" -m pip install --upgrade "mineru>=4.0,<5"
   ```
4. 现有环境的 Python 低于 3.11：停服务，用同一环境管理器以 3.11–3.14 重建环境后重装，更新服务启动配置里的解释器路径。
5. Windows 重装失败导致 CLI 损坏：在任务管理器或 PowerShell 里按 PID 结束残留的 `python.exe -m mineru.doclib.app`，再重跑完整安装；该进程运行时不要删工具目录。

## 4 本地解析服务

多数命令依赖后台服务。报 `server_not_running` 时 `mineru server start` 后重试一次；不要无理由反复重启。

```bash
mineru server start | stop | restart | status      # 机器可读状态加 --json
```

### 4.1 模型引擎与扩展包

本地 `basic`/`standard`/`advanced` 用神经网络模型，引擎由扩展包决定：

| 扩展包 | 引擎 | 安装 |
|---|---|---|
| 基础包 | ONNX + llama.cpp | 自带 |
| `torch` | + PyTorch | `mineru[torch]`（Apple Silicon 基础包已含） |
| `full` | + vLLM / lmdeploy / mlx | `mineru[full]` |

| 档位 | 引擎 | 模型下载 | 最低内存 | 加速器 |
|---|---|---|---|---|
| `basic` | ONNX | 约 0.8 GB | 2 GB | 不需要，CPU 可用 |
| `basic` | PyTorch | 约 0.8 GB | 8 GB | 建议 GPU/MPS |
| `standard`/`advanced` | ONNX + llama.cpp | 约 2 GB | 8 GB | CPU 可用，建议 Vulkan |
| `standard`/`advanced` | PyTorch + llama.cpp | 约 2 GB | 16 GB | 需 GPU/MPS，显存 8 GB 以上 |
| `standard`/`advanced` | PyTorch + vLLM/lmdeploy/mlx | 约 3 GB | 16 GB | 需 GPU/MPS，显存 8 GB 以上 |

只有内存不低于 16 GB、有 Volta 及更新的 NVIDIA GPU（可用显存 8 GB 以上）、能接受多约 5 GB 磁盘并追求吞吐时才装 `full`。`npu`/`gcu`/`musa`/`mlu`/`sdaa` 加速器需自行安装匹配的 torch/vllm，否则默认只用 CPU。

装 `full` 会替换当前环境：先停服务并确认 `running=false`，装完再启动（以下假设用 `uv tool`，其他安装方式用等价命令）：

```bash
mineru server stop
mineru server status --json
uv tool install --force "mineru[full]>=4.0,<5"
mineru server start
mineru server status --json
```

### 4.2 检测硬件

没有本地质量档位时先检测机器，再给用户选项。`supported_tiers` 为空可能只是服务未配置，不能据此断定硬件不支持。只用已有的只读命令，不为检测而装软件：

| 系统 | 命令 |
|---|---|
| macOS | `uname -m`、`sysctl -n hw.memsize`、`system_profiler SPHardwareDataType SPDisplaysDataType` |
| Linux | `uname -m`、`free -b`、`lscpu`、`nvidia-smi` |
| Windows | `(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory`、`Get-CimInstance Win32_Processor`、`nvidia-smi` |

### 4.3 选择启动档位

托管服务有两个启动档位 `basic` 和 `standard`；`standard` 服务同时提供 `basic`/`standard`/`advanced` 三种请求档位（`advanced` 只是多花推理算力）。

| 硬件 | 启动档位 | 引擎 | 扩展包 |
|---|---|---|---|
| Apple Silicon | `standard` | PyTorch + llama.cpp | `torch`（已含） |
| Intel Mac | `basic` | ONNX | 基础包 |
| NVIDIA，显存 8 GB 以上 | `standard` | PyTorch + vLLM/lmdeploy | `full` |
| NVIDIA，显存 4 GB 以上 | `basic` | PyTorch | `torch` |
| 其他加速器 | 视情况 | PyTorch / vLLM | 自行安装 |
| 较新的集成显卡 | `standard` | ONNX + llama.cpp | 基础包 |
| 无较新加速器 | `basic` | ONNX | 基础包 |

给用户选之前，先汇总检测到的硬件和每个档位的硬件状态，并推荐一个；机器不达标时，隐私允许就提远程 `standard`，否则显式 `flash`。只有用户要最高质量且接受更长耗时才提 `advanced`。未经同意不装依赖、不下载模型、不改配置、不重启服务。

### 4.4 配置托管服务

`<tier>` 取 `basic` 或 `standard`，用户同意后依次执行：

```bash
mineru-kit models download --tier <tier>
mineru-kit models verify --tier <tier>
mineru config set parse_server.local.managed_tier <tier>
mineru config set parse_server.local.mode managed
mineru server status --json
```

- 先下载并验证模型，再设 `managed_tier`，最后才设 `mode=managed`。
- 轮询 `server status --json`，目标档位健康后才使用托管解析。
- 启动失败不得自动加 `--remote`，先问用户。

## 5 遥测

Doclib 默认启用使用与诊断遥测，只含本地聚合的命令结果、档位选择、粗粒度环境类别和性能指标；不含文档内容、提取的文字或图片、文件名与路径、搜索词、密钥、用户名、主机名、原始堆栈。独立解析 SDK、`mineru-kit parse`、V1 API Server 不在此范围。

```bash
mineru telemetry status | preview | disable | enable | flush
```

启动时关闭：在 Doclib 服务环境设 `MINERU_TELEMETRY_DISABLED=1`，优先于已保存的偏好。
