# NOTICE — 署名与第三方组件

本包（devin-zh-pack）按 MIT 许可发布（见 LICENSE）。包含/派生自以下第三方成果，在此署名致谢：

## 1. devin-zh（社区词典）

- 上游仓库：https://github.com/vvvvvvvvvashhh/devin-zh （MIT License）
- 状态：上游已删除（404），本仓持有全量 MIT 快照（`data/community-devin-zh-snapshot/`，
  含原版 LICENSE 与 README）
- 本包词典中约 2,434 条词条经键名归一化匹配自该项目的译文，随本包以 MIT 继续
  分发，其许可文本如下（原样保留）：

> MIT License — Copyright (c) 2025 vvvvvvvvvashhh
>
> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all
> copies or substantial portions of the Software.

（以快照目录内原版 LICENSE 文件为准）

## 2. VS Code 中文语言包（ms-ceintl）

- 扩展：`ms-ceintl.vscode-language-pack-zh-hans`（Microsoft / VS Code 语言包项目，
  MIT License，其 `LICENSE.md` 随包内 `payload/langpack/` 目录原样分发）
- 本包内核层 = 该官方语言包 ∪ 本仓手译补串（agentHost/sessions/aiCustomization 等
  Devin 自有模块约数百条），预合并后整包分发

## 3. 参考项目（设计模式借鉴，未复制代码）

发行方案在策划阶段拆解并借鉴了以下两个 MIT 社区汉化项目的机制设计，特此致谢：

- [javaht/claude-desktop-zh-cn](https://github.com/javaht/claude-desktop-zh-cn)（MIT）：
  基线备份键设计、`release.json` 更新检查思路、极简免责声明风格、
  「新版未译键保留英文回退」的行为约定
- [antigravity-cn-community/Antigravity-Chinese-Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization)（MIT）：
  版本兼容校验（不兼容拒装、退出码区分）、CLI 参数白名单、FAQ 三问结构
  （装不上 / 更新失效 / 如何还原）

以上均为模式层面借鉴，未复制任何代码或译文；两项目的成果与本包无派生关系。

## 4. 本包自有部分

- 外壳词典中由多模型机翻 + 双模型共识校对 + 人工审计产出的其余约 3.1 万条，以及
  全部脚本，按本包 LICENSE（MIT）发布
- 术语与品牌词（Devin、Slack、GitHub、MCP 等保护词表）保持原文，属各自权利人
