#!/usr/bin/env python3
"""detect_env.py — 检测当前设备上可用的 Python 环境（VENV 路径）与 weasyprint 依赖。

用法（任意系统 Python 均可运行）:
    python3 detect_env.py

输出:
  - 每个 venv 候选路径的检查结果
  - 推荐 PYTHON（已有 weasyprint 的最优解释器）
  - 若全部缺失，打印可直接复制的安装命令（路径自动匹配所选解释器）

html2pdf.py 会在自身缺依赖时尝试调用本逻辑自动切换解释器；
通常无需手动运行本脚本，它用于排查「换了一台设备为什么转不了」。
"""
import glob
import os
import shutil
import subprocess
import sys

HOME = os.environ.get("HOME") or os.path.expanduser("~") or "/home/user"


def candidate_interpreters():
    """按优先级收集候选解释器路径。"""
    cands = []

    # 0) 当前解释器本身就是候选
    cands.append(sys.executable)

    # 1) WorkBuddy 托管 venv（Linux/macOS 与 Windows 两种布局）。
    #    扫描 $HOME 与 /home/user 兜底（容器/沙箱中 HOME 可能为空或指向 /root）。
    homes = [os.environ.get("HOME"), HOME, "/home/user"]
    for h in dict.fromkeys(h for h in homes if h and os.path.isdir(h)):
        cands += glob.glob(os.path.join(
            h, ".workbuddy", "binaries", "python", "envs", "default",
            "bin", "python3*"))
        cands += glob.glob(os.path.join(
            h, ".workbuddy", "binaries", "python", "envs", "default",
            "Scripts", "python*.exe"))
        cands += glob.glob(os.path.join(
            h, ".workbuddy", "binaries", "python", "versions", "*",
            "bin", "python3"))

    # 3) 系统 PATH 上的 python3
    for name in ("python3", "python"):
        p = shutil.which(name)
        if p:
            cands.append(p)

    # 去重（按原路径，绝不 realpath——venv 的 python 是指向 base 解释器的
    # 符号链接，realpath 会把 venv 入口折叠掉，导致依赖探测走错解释器）、
    # 去不存在
    seen, out = set(), []
    for c in cands:
        key = os.path.normpath(c)
        if key not in seen and os.path.isfile(c) and os.access(c, os.X_OK):
            seen.add(key)
            out.append(key)
    return out


def probe(interp):
    """返回 (ok, weasyprint版本或错误摘要)。"""
    try:
        r = subprocess.run(
            [interp, "-c",
             "import weasyprint;print(weasyprint.__version__)"],
            capture_output=True, text=True, timeout=30)
        if r.returncode == 0 and r.stdout.strip():
            return True, r.stdout.strip()
        err = (r.stderr or "").strip().splitlines()
        return False, err[-1] if err else f"exit={r.returncode}"
    except Exception as e:
        return False, str(e)


def _home_of(interp):
    """从解释器路径推导它所属环境的 HOME（用于 TMPDIR/缓存路径）。

    优先取路径里 /.workbuddy/ 之前的部分（托管 venv 与其宿主同名）；
    否则用 $HOME（空则退 /home/user）。
    """
    i = interp.find("/.workbuddy/")
    if i > 0:
        return interp[:i]
    return os.environ.get("HOME") or "/home/user"


def install_cmd(interp):
    home = _home_of(interp)
    pipdir = os.path.join(home, ".tmpbuild", "pipcache")
    return (
        f'export HOME="{home}" TMPDIR="{home}/.tmpbuild" && mkdir -p "$TMPDIR" &&\n'
        f'{interp} -m pip install --cache-dir "{pipdir}" "weasyprint==70.0" pypdf'
    )


def main():
    print("== html-to-pdf 环境检测 ==\n")
    found = []
    for i, interp in enumerate(candidate_interpreters(), 1):
        ok, ver = probe(interp)
        mark = "OK " if ok else "-- "
        ver_s = f"weasyprint {ver}" if ok else f"缺依赖 ({ver[:60]})"
        print(f"[{mark}] {interp}  ->  {ver_s}")
        if ok:
            found.append(interp)

    print()
    if found:
        # 优先推荐托管 venv（envs/default），其次任意带 weasyprint 的解释器
        best = next((c for c in found if "envs/default" in c), found[0])
        print(f"推荐 PYTHON: {best}")
        print("用法: ")
        print(f"  {best} html2pdf.py <input.html> <output.pdf>")
    else:
        print("未找到带 weasyprint 的解释器。任选上面一个 -- 的解释器执行安装：\n")
        # 安装目标优先选托管 venv（envs/default），避免污染托管基础版本目录
        target = next((c for c in candidate_interpreters()
                       if "envs/default" in c), sys.executable)
        print(f"  {install_cmd(target)}\n")
        print("装完再运行本脚本确认，然后即可使用 html2pdf.py。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
