# 命令与质量参数

## 1 质量档位

| 档位 | 中文名 | 质量与速度 | 用途 |
|---|---|---|---|
| `flash` | 极速解析 | 质量最低、最快 | 发现、预览、建索引；不作最终阅读质量 |
| `basic` | 基础解析 | 基础质量，速度适中 | 本地私有阅读或低资源本地解析 |
| `standard` | 标准解析 | 高质量，合适硬件上与 basic 相近 | 日常主动阅读和复杂文档的默认档 |
| `advanced` | 高级解析 | 普通文档同 standard，难文档更好；最慢 | 疑难文档、用户接受更久等待时 |

默认行为：

- 用户要正常阅读质量时不写 `--tier`。解析服务按 `standard` → `basic` 选，不会隐式选 `advanced`，`flash` 不是最终阅读档。
- `mineru read doc:{short_id}` 读缓存里最好的结果，不触发新解析。
- 只有用户明确要最快/预览/低成本，或接受低质量时才用 `--tier flash`。
- 正常质量不可用时，处理流程见 [troubleshooting.md](troubleshooting.md) 的恢复闸门。
- 第一次让用户选档位之前，先介绍档位体系（用户不一定知道有档位）：解析档位决定质量、速度和算力要求；托管服务档位是部署能力等级，不等于单次请求档位。简述当前可选项的取舍，推荐一项并说明理由。用中文沟通时首次提及写成「标准解析 (`standard`)」。

```bash
mineru parse "paper.pdf" --tier standard   # 也可 basic / advanced / flash
```

## 2 首次读取

```bash
mineru parse "report.pdf"                   # 内容输出到 stdout
mineru parse "report.pdf" --json            # 要结构化状态、档位、内容、续读信息时
mineru parse "report.pdf" --pages 1-10      # 页码从 1 起、含两端；r1 为末页；all 为全部
mineru parse "report.pdf" --limit 12000     # 限制输出长度
mineru parse "report.pdf" --no-wait --json  # 不等待
mineru parse "report.pdf" --wait 180 --json # 延长等待
mineru parse "report.pdf" --output ./report.md   # 用户要存文件时才用
```

规则：

- 路径含空格要加引号。`--pages` 只对 PDF 有效，对其他格式会报 `page_range_invalid`。页码用 ASCII `-` 与 `~`，不支持全角 `～` 和负页码写法。
- 只有用户要整本，或文档确认很小，才用 `--pages all`；长文档用 `--limit` 加续读。
- 拿到 locator 后改用 `mineru read`。

## 3 续读与 locator

输出里可能带续读命令，例如 `<!-- Next: mineru read doc:ab12cd3/tier:standard/page:11 -->` 或 `<!-- Next: mineru parse report.pdf --pages 11-20 -->`。除非用户要求别的页/块/格式/限额，严格照做：不猜下一页，不从第 1 页重来。非分页的长文档用 `next_request.after` 里的游标。

locator 语法（页、块从 1 起，字符偏移从 0 起，在块文本内）：

```text
doc:{short_id}
doc:{short_id}/tier:{tier}
doc:{short_id}/tier:{tier}/page:{page_no}
doc:{short_id}/tier:{tier}/page:{page_no}/block:{block_no}
doc:{short_id}/tier:{tier}/page:{page_no}/block:{block_no}/char:{offset}
```

```bash
mineru read "doc:ab12cd3/tier:standard/page:4"
mineru read "doc:ab12cd3/tier:standard/page:4/block:7" --context 2   # 页 locator 取前后页，块 locator 取前后块
mineru read "doc:ab12cd3/tier:standard/page:4" --limit 8000 --json
```

只给 `doc:{short_id}` 时取缓存中最高档结果；没有缓存就先 `parse` 或报错。

## 4 页/块图片

仅在需要视觉核对、版面证据、裁剪图、页面截图时使用：

```bash
mineru read "doc:ab12cd3/tier:standard/page:4" --format image
mineru read "doc:ab12cd3/tier:standard/page:4/block:7" --format image --output ./block-7.png
```

PDF 页图支持页 locator；PDF 块图要求有效的非空 bbox；Office 只有图片块能出块图；不默认多页导出。不加 `--output` 时输出生成的文件路径。

## 5 查找与搜索

```bash
mineru find "annual report" --ext pdf        # 按文件名/路径，不搜内容
mineru search "revenue recognition" --type pdf --min-tier basic --limit 10 --json   # 只搜已索引的内容
```

只返回 `flash` 或低质量片段而用户需要答案时，先用默认质量解析或读取目标文档再采信。不在最终输出里重复敏感的搜索片段。

## 6 状态查看

```bash
mineru show file "report.pdf"        # 也可 show parse <id> / show doc <sha256> / show scan <id>
mineru list docs                     # 也可 list files --ext pdf / list parses --status parsing / list scans --status running
```

解析超时后用 `show file` 看进行中的解析和已缓存档位；`list parses` 看排队、解析中、失败、完成的任务；需结构化输出时加 `--json`。

## 7 扫描、监视与本地库维护

```bash
mineru scan "~/Documents/project" [--no-wait --json]      # 一次性发现/刷新，不创建 watch
mineru watch add "~/Documents" [--removable]             # 常驻监视
mineru watch list | rescan <路径或id> | remove <路径或id>
mineru config parsing-rules add "*/papers/*" --tier standard --pages all   # 路径级自动解析策略；list / remove <id>
mineru config exclude-rules add "*/node_modules/*"                         # 排除发现；list / remove <id>
mineru forget "~/Documents/old.pdf" [--no-dry-run]       # 让 MinerU 忘记文件，不删源文件
mineru cleanup deleted-files | orphan-docs | temp        # 默认 dry-run；真正执行加 --no-dry-run；temp 可加 --older-than 14
```

- watch 只用于发现和建索引，默认 `flash`，结果不是最终阅读质量；主动阅读仍用 `parse`/`read`。除非解析规则明确允许，watch 不触发远程解析。
- `scan` 只刷新发现状态，不代表已解析完成。
- `forget` 不阻止监视路径被再次发现：目标是 watch 根时先移除 watch；目标在活动 watch 内时提醒之后扫描可能重新发现。
- `cleanup orphan-docs --no-dry-run` 会删除不再关联任何文件路径的缓存内容，仅用于维护。

## 8 重解析与缓存

同一文档同一档位的结果会缓存，正常阅读优先用缓存。

```bash
mineru parse "report.pdf" --force            # 本次跳过缓存重新解析，不删旧结果
mineru invalidate "report.pdf" [--tier standard]   # 让以后的解析和读取不再用已有结果，不自动重解析
```

只在用户要求重解析，或缓存确认过期/有误时使用；缓存控制不涉及删除用户文件。

## 9 配置与远程用量

```bash
mineru config show [--json]
mineru config get|set|unset "<key>" ["<value>"]    # 仅在用户给出明确配置项时才改
mineru usage [--json]                              # 远程 API 的用量与限额
```

| 环境变量 | 含义 |
|---|---|
| `MINERU_HOME` | MinerU 主目录，默认 `~/.mineru` |
| `MINERU_API_KEY` | 远程解析的 API Key，仅在远程被明确允许时使用 |

不打印配置里的密钥。远程授权规则见 [SKILL.md](../SKILL.md) 的硬性规则。

## 10 JSON 输出

`mineru parse --json` 返回 `{"parse": {解析摘要}, "content": {可读内容与续读信息}}`；解析未完成、超时或用了 `--no-wait` 时 `content` 可能为 `null`。不要删掉内容里的 locator 字段，续读和引用都要用。

错误结构：

```json
{"error": {"type": "engine_error", "code": "quality_tier_unavailable", "message": "...",
           "param": "tier", "retryable": false, "user_action": "...", "docs_url": null}}
```

按 `error.code` 分支，遵守 `retryable`，用 `user_action` 决定下一步命令或给用户的建议。错误码处理见 [troubleshooting.md](troubleshooting.md)。
