# 故障处理

## 1 正常质量恢复闸门

主动阅读请求遇到 `quality_tier_unavailable` 或 `no_engine` 时：

1. `mineru server status --json` 查看本地可用档位和解析服务状态。
2. 没有本地质量档位时，按 [setup.md](setup.md) §4.2 检测硬件。服务未配置或被禁用不等于硬件不支持。
3. 向用户列出当前可用档位；检测过硬件的，同时列出检测结果和各本地档位的硬件状态；档位介绍方式见 [usage.md](usage.md) §1。可供选择的路径：
   - 远程解析（`--remote`，会上传文档，须明确授权）；
   - 在硬件支持时启动或配置本地解析服务（可能需下载依赖和模型、改持久配置）；
   - 明确接受较低质量的本地 `flash`；
   - 明确授权改用非 MinerU 解析器。
4. 停下，等用户选择，不得为了完成任务擅自改用其他解析器。
5. 只执行用户选的路径；失败就报告，并带着剩余选项回到本闸门。

可恢复的 MinerU 配置或档位错误不等于 MinerU 不可用。

## 2 错误码

| 错误码 | 含义 | 动作 |
|---|---|---|
| `server_not_running` | 后台服务不可用 | `mineru server start` 后重试一次 |
| `quality_tier_unavailable` / `no_engine` | 正常质量或所请求档位本地不可用 | 走 §1 闸门，不自动降级 |
| `engine_unavailable` | 引擎进程不可用 | `retryable` 则重试，否则查 `mineru server status` |
| `parse_server_unavailable` | 解析服务连不上 | 查 `server status`，不改变隐私边界 |
| `tier_mismatch` | 档位不支持该输入 | 让用户选支持的档位 |
| `parse_failed` | 解析失败 | 报告失败；隐私规则允许时才建议换档 |
| `parse_timeout` | 超时 | 加大 `--wait`、查状态，或用户接受时降档 |
| `parse_oom` | 内存/显存耗尽 | 建议降档、缩小 `--pages`，远程须经许可 |
| `remote_not_allowed` | 可能需要远程但未授权 | 问用户能否上传，不自行加 `--remote` |
| `invalid_api_key` | Key 无效 | 让用户设置有效 Key |
| `quota_exceeded` | 远程配额用尽 | 建议等待或改本地 |
| `rate_limit_exceeded` | 远程限流 | 适当时稍后重试 |
| `file_not_found` | 路径或文件 id 不存在 | 问正确路径，或 `mineru find` |
| `file_permission_denied` | 文件不可读 | 让用户修权限 |
| `file_type_unsupported` | 格式不支持 | 如实告知 |
| `file_encrypted` | 有密码 | 要无密码副本 |
| `file_corrupted` | 文件损坏 | 要有效副本 |
| `page_range_invalid` | PDF `--pages` 值错，或对非 PDF 用了 `--pages` | 改正范围，或去掉以解析全文 |
| `parse_not_required` | 输入是可直接读的文本文件 | 直接读源文件，不再 `parse` |
| `not_cached` / `cache_miss` | 缓存内容不存在 | 先 `mineru parse` |

## 3 重试规则

- 服务启动等瞬时错误，或明确 `retryable` 的错误，重试一次；解析失败不无限重试。
- 无理由不改变档位、页范围、远程/本地隐私边界；恢复期间不得擅自加 `--remote`。
