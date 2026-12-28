---
name: <技能名，小写连字符，如 review-sop>
description: "<一句话说明（30字内） + 触发关键词。关键词是跨平台检索的唯一依据，必须覆盖用户可能的口语表达，如：竞品分析、对比竞品、周报、复盘。>"
version: "0.1.0"
author: "<蒸馏者>"
created: "<YYYY-MM-DD>"
updated: "<YYYY-MM-DD>"
source: "<蒸馏源材料，如：《穷查理宝典》第X章 / 对话记录 / 视频链接>"
morph: "skill"          # 由 distill-judge 判定，勿手改
scope: "<cross-domain | domain>"   # 跨领域 or 主题
---

# <技能名>

> **Goal**: <一句话：这个 skill 让 agent 做到什么>。
> **Source**: <蒸馏源材料>（蒸馏自 <日期>）

## When to Use

**触发场景**（A2 维度，从用户的哪些话/哪些任务触发）：
- <场景1，如：用户说"帮我做竞品分析"、"对比一下A和B">
- <场景2>

## When NOT to Use

**以下情况不要触发**（B 维度）：
- <边界1，如：只要求信息罗列不需要结论时>
- <边界2>

## Core Principles

<把材料中的方法论用自己的话重写为 agent 可遵守的规则，3-8条。I 维度>
1. <规则1>
2. <规则2>

## Execution Steps

<面向 agent 的可执行步骤，E 维度。步骤要具体到能直接执行，含输入/输出/判断点>
1. **<步骤名>**：<做什么，产出什么>
   - 输入：...
   - 判断：如果...则...
2. ...

## Evidence / Cases

<材料中的原始案例或实例，A1 维度。保留可验证的细节>

## Boundaries & Blindspots

<边界与盲点，B 维度：这个方法在什么情况下失效、什么坑要避开>
- <失效条件>
- <已知盲点>

## Related Skills

<Zettelkasten 链接：依赖、对比、可组合的其他 skill>
- 依赖：<skill 名>
- 可组合：<skill 名>

## Acceptance Check（验收标准）

<全流程 skill 必须过压力测试：给出1-3个含诱饵的测试问题，agent 能正确触发并执行>
- [ ] 测试1：<问题> → 预期：<行为>
- [ ] 测试2：<问题> → 预期：<行为>
