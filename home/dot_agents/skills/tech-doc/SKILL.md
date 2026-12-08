---
name: tech-doc
description: 撰写或审查工程技术文档：算法原理与参数整定说明、标定报告与性能测试报告、软件架构与详细设计说明书（SAD/SDD）、单篇架构设计、模块详细设计与接口，以及已成稿文档与代码、规格、试验记录的一致性审查。触发词：算法说明、原理推导、参数整定、标定报告、性能测试报告、SAD、SDD、软件架构与详细设计说明书、架构设计、详细设计、接口说明、文档审查、公式与图表规范。不适用：PDF/Word 转换与转换稿清洗（用 doc-convert），生成或校验 Excel 参数计算工作簿（用 param-excel）。
---

# 技术文档撰写与审查

## 路由表

先确定文档类型，只读该类型对应的文件；所有类型都要遵守 standard.md。

| 情形 | 读 | 何时读 |
|---|---|---|
| 任何撰写、重构、审查 | [references/standard.md](references/standard.md) | 动笔前：文风、扩展说明、图表、公式、术语、正反例的唯一规范源 |
| 算法原理、推导、参数整定 | [references/templates/algorithm.md](references/templates/algorithm.md) | 写或改单个算法的说明 |
| 写算法说明、想看成品的密度和版式 | [references/example-lowpass.md](references/example-lowpass.md) | 不确定「写到什么程度」时对照；不是项目实现依据 |
| 标定报告、性能测试报告 | [references/templates/calibration-report.md](references/templates/calibration-report.md) | 记录工况、参数变更、测量和判定 |
| 软件架构与详细设计说明书（SAD/SDD 合编、结构级） | [references/templates/sad-sdd.md](references/templates/sad-sdd.md) | 写或更新整套软件的结构级 SAD/SDD 说明书（七章骨架 + SDD 三段式 + 数据字典/故障/安全/通信附录） |
| 软件架构设计（单篇） | [references/templates/architecture.md](references/templates/architecture.md) | 仅梳理模块职责、依赖、部署、调度 |
| 详细设计、模块接口（单模块/代码级） | [references/templates/detailed-design.md](references/templates/detailed-design.md) | 记录单模块接口契约、执行逻辑、时序、状态 |
| 审查已成稿文档；撰写完成后自检 | [references/review.md](references/review.md) | 交付前，或被要求核对文档与代码、规格、记录是否一致 |
| 通信协议、外设驱动、故障保护、控制逻辑与状态机、软件交付 | 无专用模板 | 按 standard §3 选表达方式（协议表、时序图、故障矩阵、状态图、版本清单），内容范围以任务为准 |

## 撰写流程

1. **明确任务**：对象、目标、保留什么、删掉什么；缺的向用户问清，不猜。需求模糊时先用 plan 模式读相关文件，拆成可检查的步骤，批准后再改。
2. **确定范围**：文档类型、目标读者、用途、适用版本；更新现有文档时保留适用的术语、编号和引用。
3. **收集依据**：从源码、配置、规格、已有文档、原始记录提取结论、参数、公式、约束、验证依据；来源冲突或条件缺失时，定位到受影响的结论并标「待确认」。
4. **按模板起草**：选路由表中对应的模板，省去没有独立用途的章节，不省略影响实现、评审、复现的技术细节。
5. **自检**：对照 [review.md](references/review.md) 的检查项，修正后再交付。
6. **汇报**：先给成果，再给验证结果和待确认项，不复述需求。
7. **沉淀**：过程中发现的问题先修文件；新规则写进 standard.md 对应章节，不另起重复的文件。

## 审查流程

按 [review.md](references/review.md) 的「审查流程」和「检查项」执行：独立交叉验证，每项发现给出影响、位置、依据、预期修订；修订正文须有用户授权。

## 边界

- 公式映射到 Excel、EQ 追溯、重算验证：用 param-excel。本 skill 只写算法说明本身。
- 工程文档的原始材料是 PDF/Word 时，先用 doc-convert 转成 Markdown。
- 项目的工具分工与导出流程以项目约定文档为准，不在本 skill 内重复。
