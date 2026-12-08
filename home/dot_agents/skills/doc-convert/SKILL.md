---
name: doc-convert
description: 用 MinerU 读取、OCR、解析、检索和引用本地文档（PDF、扫描件、图片、Word、PowerPoint、Excel、EPUB、OFD、HTML、CSV 等），把它们转成 Markdown，并清理 PDF/Word 转换后的 Markdown 格式（只清洗版式，不改写内容）。触发词：PDF 转 Markdown、扫描件、OCR、图片识别、读取文档、提取表格、转换稿清洗、页眉页脚。不适用：撰写或审查技术文档（用 tech-doc），生成或校验 Excel 参数表（用 param-excel），纯文本文件（.txt/.md/.rst/.tex 直接读）。
---

# 文档转换（MinerU）

`mineru` 命令行把本地文档解析成可读内容，支持按页/块续读，并返回稳定的定位符（locator）供引用。它不是 RAG 框架，也不是向量库。除非用户另有要求或 MinerU 不可用，优先用它，不自己重写 PDF/OCR 提取。

## 支持的输入

| 类型 | 扩展名 | 质量档位 |
|---|---|---|
| PDF（含扫描件）、图片 | `.pdf` `.png` `.jpg` `.jpeg` `.webp` `.gif` `.bmp` `.tiff` `.jp2` | `flash` / `basic` / `standard` / `advanced` |
| Office 与其他 | `.doc(x)` `.ppt(x)` `.xls(x)` `.rtf` `.odt` `.ods` `.odp` `.epub` `.ofd` `.html` `.htm` `.mhtml` `.csv` `.tsv` | 仅本地 `flash` |

## 何时读哪个文件

| 情形 | 读 |
|---|---|
| 命令未安装、版本不符、要装或升级、配置本地解析服务、遥测 | [references/setup.md](references/setup.md) |
| 日常命令、质量档位怎么选、locator 语法、搜索、缓存、配置、JSON 输出 | [references/usage.md](references/usage.md) |
| 命令报错、`quality_tier_unavailable` / `no_engine` 等需要用户选择的恢复场景 | [references/troubleshooting.md](references/troubleshooting.md) |

## 标准流程

| 用户意图 | 动作 |
|---|---|
| 给了文件路径，要内容 | `mineru parse <文件> --json`，从 `content.content` 作答 |
| 给了 `doc:...` locator | `mineru read <locator>`，不要重新解析 |
| 接着上次读 | 严格执行输出里的 `<!-- Next: ... -->` 或 `next_request` |
| 要某页/某块 | `mineru read <locator>`（要看图加 `--format image`） |
| 按文件名找文件 | `mineru find` |
| 在已索引文档里搜内容 | `mineru search`，需要准确答案时再对目标文档 `parse`/`read` |
| 查状态 | `mineru show` / `mineru list` |
| 强制重解析 | `mineru parse --force` 或 `mineru invalidate` |

长文档用 `--limit` 加续读，不整本读入上下文；默认只读首个页窗口（通常 1–10 页）。

## 硬性规则

- 命令行为判断用 `--json`，按 `error.code` 和 `next_request` 分支，不按 `message` 文字分支。
- 保留 locator，用于引用和续读。
- 默认本地解析。`--remote` 会上传文档：必须先问用户；敏感、机密、法律、医疗、财务、个人资料一律留在本地，除非用户明确授权。已配置远程地址或 API Key 不等于授权。本地失败不得静默改用远程。
- 以下操作先问用户：`--remote`、改持久配置、添加 watch、停止或重启服务、使缓存失效、`forget --no-dry-run`、`cleanup --no-dry-run`。
- 不把 `flash` 当最终阅读质量；不删用户源文件；不输出密钥和不必要的本地路径。
- 遇到可恢复的引擎或配置错误，按 [troubleshooting.md](references/troubleshooting.md) 的闸门让用户选，选定前不改用其他解析器。

## 输出要求（回答用户时）

- 依据解析内容作答，不凭空假设；需要可追溯时给 locator，例如「质保期 24 个月（doc:ab12cd3/tier:standard/page:7/block:3）」。
- 优先短引文加页/块引用，不大段照抄。
- 内容被截断时说明「仅基于已读页/块」，涉及未读部分先续读再下结论。
- 表格、公式、图和版式敏感的问题，读对应页/块，必要时取图。

## 清理转换稿（只清格式，不改写）

输入是已有的转换结果（连同配套图片）；若只有原始 PDF/Word，先按上面的流程得到转换结果。读取项目根目录 `AGENTS.md` 中「文档格式整理」一节作为项目约定。

1. 记录被删除附属信息的判定依据；分批处理确定重复的页眉、页脚、页码；再修复断行、标题、列表、表格、公式块和图片引用。疑似识别错误和用途不明的内容原样保留。批量任务按项目规则选执行模型。
2. 用程序化 Diff 对照输入与结果，只归一化本次允许改动的格式和明确识别的版面附属项。
3. 逐项核对数值、单位、公式、表格行列、图片引用和内容顺序，解释剩余差异。
