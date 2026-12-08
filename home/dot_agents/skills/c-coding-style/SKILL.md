---
name: c-coding-style
description: >-
  Applies embedded C coding standards for naming, state machines, control flow,
  numeric safety, periodic tasks, file layout, reviews, and internal-function
  refactoring. Use when writing, modifying, reviewing, or refactoring C code,
  especially in Ampere_PwrMotor or other firmware with this skill.
---

# 嵌入式 C 编码规范

规范正文全部在同目录 `.mdx` 里。本文件只做触发与按场景读取。改约定只改对应 `.mdx`，不要把细则抄回这里。

给人看的总览是 [README.mdx](README.mdx)。

## 怎么加载

1. 先按当前任务读下面路由表里对应的 `.mdx`。路径一律用正斜杠。
2. 当前仓库是 Ampere_PwrMotor 时，再读 [adapters/ampere-pwrmotor.mdx](adapters/ampere-pwrmotor.mdx)。项目符号以适配层为准。
3. 需要对照代码时读 [examples/patterns.mdx](examples/patterns.mdx)。
4. 动手前看现有模块边界、调用链、周期、状态写入者和故障保护。不顺手改无关代码。

## 场景路由

| 场景 | 先读 |
| --- | --- |
| 命名、类型、接口、布尔、单位 | [standards/naming-and-types.mdx](standards/naming-and-types.mdx) |
| 状态机、`if-else`、单一出口 | [standards/control-flow-and-fsm.mdx](standards/control-flow-and-fsm.mdx) |
| 限幅、实时性、故障、控制连续性 | [standards/numeric-and-safety.mdx](standards/numeric-and-safety.mdx) |
| 周期入口、同层组件、三文件布局 | [standards/architecture-and-tasks.mdx](standards/architecture-and-tasks.mdx) |
| 排版与注释 | [standards/formatting-and-comments.mdx](standards/formatting-and-comments.mdx) |
| 编译、静态检查、验证 | [workflows/review-checklist.mdx](workflows/review-checklist.mdx) |
| 收内部函数、去掉短处理包装 | [workflows/refactor-guide.mdx](workflows/refactor-guide.mdx) |
| 写法对照 | [examples/patterns.mdx](examples/patterns.mdx) |
| Ampere_PwrMotor 符号、节拍、旧宏 | [adapters/ampere-pwrmotor.mdx](adapters/ampere-pwrmotor.mdx) |

新建或改模块时，至少读命名、控制流、周期入口三份；审查时再加验证清单；整理私有函数时加整改指南。
