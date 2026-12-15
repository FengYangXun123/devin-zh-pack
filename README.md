# devin-zh-pack — Devin Desktop 简体中文语言包

**English** | [简体中文](#简体中文)

A community Simplified Chinese language pack for [Devin Desktop](https://docs.devin.ai/zh/desktop)
(Cognition's agent-native desktop app, VS Code-based). Self-contained installer,
fully offline, no telemetry, fully reversible.

- **Shell UI** (Devin React layer): **99.98%** coverage against 3.17.19 (38,742 / 38,743 keys)
- **Editor kernel** (VS Code layer): official zh-hans language pack ∪ 126 hand-translated
  extras, **84.16%** (23,252 / 27,628)
- Tested end-to-end on **Windows x64** (install → uninstall → reinstall round-trip);
  cross-platform catalog compatibility was verified on **macOS (darwin-arm64)** and
  **Windows arm64** in the 3.14 era (same commit, identical catalogs)

## Install (Windows / macOS)

1. Install Devin Desktop from the [official channel](https://docs.devin.ai/zh/desktop/releases)
2. **Fully quit Devin**
3. Grab the latest release zip, extract, then:
   - Windows: double-click `安装汉化.bat` → choose `2` → press any key to exit
   - macOS: double-click `install.command` → choose `2`
4. Start Devin — Chinese UI

Requires Python 3.8+ (stdlib only). The Windows launcher guides you through
installing Python (`winget install Python.Python.3.12`) if missing.

CLI: `python3 install.py --kernel` / `--check` / `--remove --kernel` / `--menu`.

## Notes

- Devin **auto-updates overwrite the shell localization** — after an update, just
  re-run the installer; it re-baselines automatically and clears the kernel
  language-pack cache.
- Server-driven content (model picker entries, third-party agent descriptions) is
  not translatable by design and stays English. Product/mode names (Fusion, Ultra,
  SWE-2, …) intentionally stay in English to match official docs.
- A handful of hard-garbage keys intentionally fall back to English.

See [NOTICE.md](NOTICE.md) for full attribution. MIT licensed. This is a community
project, not affiliated with Cognition or Codeium — **always get the app itself from
the official channel**.

---

<h2 id="简体中文">简体中文</h2>

[Devin Desktop](https://docs.devin.ai/zh/desktop)（Cognition 官方桌面端，基于 VS Code 内核）
的**社区简体中文语言包**。双层汉化，一个安装器搞定，自包含、完全离线、无遥测、可完整还原。

| 层 | 做法 | 覆盖率（对 3.17.19 实测） |
|---|---|---|
| 外壳（Devin React 界面） | i18next 中文资源包注入 | **38,742 / 38,743 = 99.98%**（1 条 JSON 示例串保留英文，另有数值型/空值伪键回退） |
| 内核（VS Code 编辑器区） | 官方简体中文语言包 ∪ 126 条手译补串，预合并整包分发 | **23,252 / 27,628 = 84.16%** |

词典经多模型翻译 + 双模型共识校对 + 独立审读三道工序；品牌词、URL、占位符、快捷键标记均有闸门保护。

### 安装

**Windows**（含 x64 / arm64）

1. 从 [官方渠道](https://docs.devin.ai/zh/desktop/releases) 安装 Devin Desktop
2. **完全退出 Devin**
3. 下载最新 Release 的 zip 并解压，双击 `安装汉化.bat` → 选 `2`（外壳 + 内核，推荐）→ 按任意键退出
4. 启动 Devin，界面即为简体中文

> 没有 Python？安装器会给出引导（`winget install Python.Python.3.12`，安装时勾选 "Add python.exe to PATH"）。

**macOS**（Apple Silicon / Intel）

1. 安装 Devin.app；解压本包
2. 双击 `install.command`（首次运行如被 Gatekeeper 拦截：右键 → 打开）
3. 选 `2`，重启 Devin 生效

**命令行**（三平台通用）

```bash
python3 install.py --kernel          # 只装内核语言包
python3 install.py --menu            # 交互菜单（安装/体检/卸载）
python3 install.py --check           # 只读体检（覆盖率/安装状态）
python3 install.py --remove --kernel # 完整卸载，还原英文
```

前置：Python 3.8+（仅标准库）；node 可选（启用语法闸门增强）。

### 特点

- **自包含、完全离线**：终端用户无需自备 VS Code 或访问扩展市场；安装过程不联网、无遥测
- **不碰更新通道**：不禁用自动更新、不改 product.json 更新地址——官方行为保持原样
- **内容发现式安装**：按内容签名定位入口文件，不依赖构建哈希，对官方新版本大概率直接可用
- **可逆**：安装即备份（`.zhorig` 基线），一键完整卸载还原英文（含语言偏好与语言包缓存回收）
- **自我校验**：payload sha256 自检 + 包内 `checksums.txt` 逐文件清单，损坏即拒装
- **运行保护**：检测到 Devin 正在运行时拒绝安装，避免写坏用户数据

### 平台支持与验证级别（如实标注）

| 平台 | 验证级别 |
|---|---|
| Windows x64 | **全链路实测**：安装 / 卸载 / 重装 / 更新恢复多轮 |
| Windows arm64 | 官方实包解包验证：commit 一致、catalog 逐键一致、内核语言包逐字节一致；真机装机验收待反馈 |
| macOS (darwin-arm64) | 同上（官方 dmg 实物验证）；真机装机验收待反馈 |
| Linux | 与 Windows 同构（官方 deb 同 commit 已验证）；可用 WSLg 验收 |

针对版本：**Devin Desktop 3.17.19**（官方 stable，2026-12-14，commit 5c0422a9）。3.17 线仅 Windows x64 完成往返实测（文件层 + 便携版 GUI 实测）。旧版 3.14 / 3.15 / 3.16 的多平台结论见 git 历史。

### 更新与恢复

Devin **自动更新会覆盖外壳汉化**（界面回英文）——这是官方更新机制决定的，本包不做任何干预。
更新完成后**重跑安装器**即可恢复中文；安装器会自动重建基线并清理内核语言包缓存。

### 已知边界（如实标注）

1. **内核层约 84%**：VS Code 内核深处（Devin 自有 `agentHost` / `sessions` / `aiCustomization` 等模块约 4,370 条）仍有英文
2. **服务端下发内容不翻译**：模型选择器的条目与描述、第三方 Agent 卡片简介等由服务器动态下发，非静态资源，词典结构性够不着——保留英文
3. **首次启动 onboarding 向导为英文**：该向导是独立 React bundle（`ws-onb-*` 不在词典注册表），历代版本同样如此，非本版回归；登录进入主界面后为中文
4. **模式 / 档位名与模型名保留英文**：Fusion / Ultra / Normal / Lite、SWE-2、GPT-6.2 Sol 等为产品专名，与官方文档及界面保持一致
5. 3 条 `sessionRejected` 数值型字段（`0.0`）按数据不译规则回退英文

### 卸载

交互菜单选 `4`，或 `python3 install.py --remove --kernel`——完整还原英文，包括语言偏好设置与语言包运行时缓存的回收。

### 鸣谢与许可

**直接构成包内容的第三方成果：**

- [ms-ceintl.vscode-language-pack-zh-hans](https://github.com/microsoft/vscode-loc) — Microsoft / VS Code 语言包项目（MIT），本包内核层的基础
- [vvvvvvvvvashhh/devin-zh](https://github.com/vvvvvvvvvashhh/devin-zh) — 社区词典（MIT，活跃；本包约 2,434 条词条源自该项目，整合快照经比对与上游逐字节一致）

**设计模式借鉴（未复制代码，特此致谢）：**

- [javaht/claude-desktop-zh-cn](https://github.com/javaht/claude-desktop-zh-cn)（MIT，8.7k★）— 基线备份与还原设计、更新检查思路、极简免责风格
- [antigravity-cn-community/Antigravity-Chinese-Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization)（MIT）— 版本兼容校验拒装、CLI 参数白名单、FAQ 结构

**上游生态：**

- [Cognition](https://cognition.ai) 与 [VS Code](https://github.com/microsoft/vscode)（MIT）— Devin Desktop 及其内核的作者；本包只是语言增强层

本包其余约 3.7 万条词典与全部脚本：多模型翻译 + 双模型共识校对 + 独立审读产出，按 MIT 发布。详见 [NOTICE.md](NOTICE.md) 与 [LICENSE](LICENSE)。

### 免责声明

本项目是社区第三方语言增强包，与 Cognition（Devin）、Codeium 均无关联；Devin、Windsurf 等名称与商标归各自权利人所有。**请务必从官方渠道获取应用本体**；本包不修改、不分发应用本体，不修改其更新与遥测行为。使用本包产生的任何问题由使用者自担。

### 反馈

- 漏翻 / 错翻 / 新版本不适用：请开 Issue 并附 `python3 install.py --check` 的输出
- 更新应用版本后汉化消失属预期行为，重跑安装器即可
