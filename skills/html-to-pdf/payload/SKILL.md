---
name: html-to-pdf
display_name: HTML 转 PDF
display_name_en: HTML to PDF
description: 将本地 HTML 文件（含内联 SVG 图形、中文、公式排版）高保真转换为 A4 PDF，用 weasyprint 70 渲染并附分页/字体/环境坑的完整解法。本 skill 应在用户要求「把 HTML 导出/转换/打印成 PDF」「生成 PDF 版本」时使用；也适用于把报告、学习资料、网页文档转成可打印 PDF 的任务。
description_zh: 将本地 HTML（含内联 SVG、中文、公式）高保真转换为可直接打印的 A4 PDF：自动修复常见环境问题（临时目录/HOME/依赖版本），内置实测有效的中文排版与分页规则，并附跨设备环境检测命令与渲染抽查验收清单。
description_en: Faithfully convert local HTML files (with inline SVG, CJK text, and formula typography) to print-ready A4 PDF via weasyprint 70. Auto-fixes common environment pitfalls (TMPDIR/HOME/pinned deps), ships battle-tested CJK pagination rules, plus a cross-device env-detection command and a post-conversion visual QA checklist.
version: 1.0.0
author: D先生
---

# HTML 转 PDF

## Overview

把 HTML 转成可直接打印的 A4 PDF。核心工具是 weasyprint ≥60（内置 SVG 渲染器，无需 cairo）；本 skill 的脚本已内置本机全部环境坑的解法（临时目录、HOME、版本钉死），并附带实测有效的中文排版与分页规则。

## 快速开始

**任意设备、任意 python3 都可直接启动**——脚本缺 weasyprint 时会自动在常见位置
（`~/.workbuddy/binaries/python/envs/default/...`，兼容 Linux/macOS 与 Windows 布局）
找到托管 venv 并自动切换执行：

```bash
python3 ~/.workbuddy/skills/html-to-pdf/scripts/html2pdf.py <input.html> <output.pdf>
```

可选参数：`--margin "14mm 12mm"`（页边距）、`--font "Noto Sans CJK SC"`（正文字体）、`--no-break-avoid`（关闭防拆分规则）。

## 换设备跑不起来时：环境检测

运行同目录的检测脚本，它会逐个探测候选解释器（托管 venv、系统 PATH），报告每处的
weasyprint 可用性，给出**推荐 PYTHON** 与**与本机路径匹配的安装命令**：

```bash
python3 ~/.workbuddy/skills/html-to-pdf/scripts/detect_env.py
```

- 有「推荐 PYTHON」→ 直接按其用法行执行即可。
- 全部缺失 → 复制它输出的安装命令执行，装完再跑一遍确认。

## 首次使用前的安装（已装则跳过）

```bash
export HOME=/home/user TMPDIR=/home/user/.tmpbuild
/home/user/.workbuddy/binaries/python/envs/default/bin/python -m pip install \
  --cache-dir /home/user/.tmpbuild/pipcache "weasyprint==70.0" pypdf
```

## 转换后必须做渲染抽查

weasyprint 不执行 JS，且不同版本 SVG 支持差异大，**必须目检**再交付：

```bash
# 导出第 N 页为图片（低分辨率即可），再用 Read 工具查看图片
pdftoppm -png -r 50 -f 2 -l 3 <output.pdf> /home/user/.tmpbuild/chk
```

重点检查：① 中文是否正常（豆腐块 = 字体问题）；② 内联 SVG 图形是否完整渲染（空白/只剩文字 = 版本太旧）；③ 分页处是否把图和图注劈开。

## 环境坑清单（每条都实测踩过，勿绕开验证直接改）

| 坑 | 症状 | 解法 |
|---|---|---|
| `/tmp` 是 10MB tmpfs | pip/npm 报 `No space left on device` | `TMPDIR=/home/user/.tmpbuild` |
| 后台 Bash 无 HOME | pip 覆盖安装时报 trash 钩子 fail-closed | `export HOME=/home/user XDG_DATA_HOME=/home/user/.local/share` |
| pip 镜像 `--upgrade` 不生效 | 装完仍是旧版 | **钉死版本号**：`weasyprint==70.0` |
| weasyprint 47 的 cairosvg 渲染不了 SVG | 图形区空白、只剩图注 | 必须 ≥60（70.0 实测正常） |
| npm 缓存指向 `/root/.npm`（不可写） | npm install 直接失败 | `--cache /home/user/.tmpbuild/npmcache`（本 skill 不需要 npm） |

## 排版与分页规则（实测有效）

- 字体：`font-family: "Noto Sans CJK SC", sans-serif`（本机已装 Noto CJK；PingFang/微软雅黑仅 Windows/mac 有）。
- 页面：`@page { size: A4; margin: 14mm 12mm; }`。
- **分页的取舍**：`figure / .fig / .ex / .block / table / pre` 加 `break-inside: avoid`（图和图注不许劈开）；但**大容器（如 .card）不要整体防拆**——整卡防拆会把大卡片推到下一页，页尾留白严重。标题加 `break-after: avoid` 防止「标题孤行」。
- 网页用的 `max-width` 容器在打印时要去掉（`.wrap { max-width: none }`），否则两侧大量空白。

## 验收清单

1. `pypdf` 读页数正常、无报错。
2. 抽查 2–3 页图片：中文、SVG 图形、分数/上标公式渲染正常。
3. 分页处无「图在页尾、图注在下页」。

## Resources

### scripts/
- `html2pdf.py`：主转换脚本。内置环境修复（HOME/TMPDIR）、**跨设备 VENV 自动检测与切换**（缺依赖时 re-exec 到托管 venv）、默认排版规则、转换后页数统计。
- `detect_env.py`：环境检测命令。逐个探测候选解释器的 weasyprint 可用性，输出推荐解释器与路径自适应的安装命令；排查「换设备为什么转不了」用。
