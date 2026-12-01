#!/usr/bin/env /home/user/.workbuddy/binaries/python/envs/default/bin/python3
"""html2pdf.py — 将本地 HTML 文件高保真转换为 A4 PDF（weasyprint 70）。

用法（任意 python3 均可启动；缺依赖时自动切换到托管 venv）:
    python3 html2pdf.py <input.html> <output.pdf> [--margin "14mm 12mm"]
                        [--no-break-avoid] [--font "Noto Sans CJK SC"]

环境坑已在此脚本内自动处理（HOME / TMPDIR / 跨设备 VENV 检测）。
换设备跑不起来时，先运行同目录的 detect_env.py 排查。
转换完成后自动输出 PDF 页数；渲染抽查用 pdftoppm 自行导样页。
"""
import argparse
import glob
import os
import sys

# ---- 环境修复（必须在使用任何库写临时文件之前）----
os.environ.setdefault("HOME", "/home/user")
os.environ.setdefault("TMPDIR", "/home/user/.tmpbuild")   # /tmp 是 10MB tmpfs，会 No space left
os.makedirs(os.environ["TMPDIR"], exist_ok=True)


def _has_weasyprint(interp):
    """探测某解释器是否装有 weasyprint（子进程探测，不影响当前进程）。"""
    import subprocess
    try:
        r = subprocess.run(
            [interp, "-c", "import weasyprint;print(1)"],
            capture_output=True, text=True, timeout=30)
        return r.returncode == 0 and r.stdout.strip() == "1"
    except Exception:
        return False


def resolve_interpreter():
    """当前解释器缺 weasyprint 时，在常见位置找托管 venv 并自动切换（re-exec）。

    覆盖 Linux/macOS（.../envs/default/bin/python3*）与
    Windows（.../envs/default/Scripts/python*.exe）两种布局；
    除 $HOME 外还扫描 /home/user 兜底（容器/沙箱中 HOME 可能指向 /root）。
    找不到则提示运行 detect_env.py。
    """
    if _has_weasyprint(sys.executable):
        return
    here = os.path.realpath(__file__)
    homes = [os.environ.get("HOME", os.path.expanduser("~")), "/home/user"]
    pats = []
    for h in dict.fromkeys(h for h in homes if h and os.path.isdir(h)):
        pats += [
            os.path.join(h, ".workbuddy", "binaries", "python", "envs",
                         "default", "bin", "python3*"),
            os.path.join(h, ".workbuddy", "binaries", "python", "envs",
                         "default", "Scripts", "python*.exe"),
        ]
    for pat in pats:
        for cand in glob.glob(pat):
            if os.path.isfile(cand) and os.access(cand, os.X_OK) \
                    and _has_weasyprint(cand):
                print(f"[html2pdf] 当前解释器缺 weasyprint，"
                      f"自动切换到 {cand} 重新执行……", flush=True)
                os.execv(cand, [cand, here] + sys.argv[1:])
    sys.exit(
        "[html2pdf] 未找到带 weasyprint 的 Python 环境。先运行环境检测:\n"
        "  python3 ~/.workbuddy/skills/html-to-pdf/scripts/detect_env.py\n"
        "按其输出的安装命令装好依赖后重试。"
    )


resolve_interpreter()


def ensure_deps():
    try:
        import weasyprint  # noqa: F401
    except ImportError:
        sys.exit(
            "[html2pdf] weasyprint 不可用。运行环境检测:\n"
            "  python3 ~/.workbuddy/skills/html-to-pdf/scripts/detect_env.py\n"
            "按输出安装（必须钉版本号 'weasyprint==70.0'，>=60 才有内置 SVG 渲染器；\n"
            "本镜像 pip --upgrade 不生效，后台运行缺 HOME 会让 pip 的 trash 钩子 fail-closed）。"
        )


def main():
    ap = argparse.ArgumentParser(description="HTML -> A4 PDF (weasyprint)")
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--margin", default="14mm 12mm")
    ap.add_argument("--font", default="Noto Sans CJK SC")
    ap.add_argument("--no-break-avoid", action="store_true",
                    help="关闭原子分页规则(适合长文档且不介意图被劈开)")
    a = ap.parse_args()

    ensure_deps()
    if not os.path.isfile(a.input):
        sys.exit(f"[html2pdf] 输入文件不存在: {a.input}")

    import logging
    logging.getLogger("weasyprint").setLevel(logging.ERROR)
    from weasyprint import HTML, CSS

    rules = [
        f'@page {{ size: A4; margin: {a.margin}; }}',
        f'body {{ font-family: "{a.font}", sans-serif; }}',
        '.wrap, .container { max-width: none; padding: 0; }',
        'h2, h3 { break-after: avoid; }',
    ]
    if not a.no_break_avoid:
        rules.append('figure, .fig, .ex, .block, table, pre { break-inside: avoid; }')

    HTML(filename=a.input).write_pdf(a.output, stylesheets=[CSS(string="\n".join(rules))])

    try:
        from pypdf import PdfReader
        print(f"[html2pdf] OK: {a.output} ({len(PdfReader(a.output).pages)} 页)")
    except Exception:
        print(f"[html2pdf] OK: {a.output}（pypdf 未装，未统计页数）")


if __name__ == "__main__":
    main()
