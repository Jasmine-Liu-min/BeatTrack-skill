"""环境与资料完整性检查。
用法: python check.py [--fix]
  --fix  自动修复可修复的问题（创建缺失目录、安装依赖）
"""
import subprocess
import sys
from pathlib import Path

PROJ = Path(__file__).resolve().parent.parent.parent.parent.parent  # BeatTrack2.2/

REQUIRED_DIRS = ["input", "output", "history"]
REQUIRED_DEPS = ["pdfplumber", "docx", "openpyxl"]
INPUT_EXTS = {".pdf", ".docx"}
HISTORY_XLSX = "埋点整合表.xlsx"


def check_dirs(fix=False):
    issues = []
    for d in REQUIRED_DIRS:
        p = PROJ / d
        if not p.is_dir():
            if fix:
                p.mkdir(parents=True, exist_ok=True)
                print(f"  ✓ 已创建 {d}/")
            else:
                issues.append(f"缺少目录: {d}/")
    return issues


def check_deps(fix=False):
    issues = []
    missing = []
    for mod in REQUIRED_DEPS:
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)
    if missing:
        if fix:
            req = PROJ / "requirements.txt"
            if req.exists():
                subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(req)],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print(f"  ✓ 已安装依赖")
            else:
                issues.append(f"缺少依赖且无 requirements.txt: {', '.join(missing)}")
        else:
            issues.append(f"缺少 Python 依赖: {', '.join(missing)}，运行 pip install -r requirements.txt")
    return issues


def check_input():
    issues = []
    inp = PROJ / "input"
    if not inp.is_dir():
        return ["input/ 目录不存在"]
    files = [f for f in inp.iterdir() if f.suffix.lower() in INPUT_EXTS]
    if not files:
        issues.append("input/ 目录为空，请放入需求文档（PDF/DOCX）")
    else:
        print(f"  ✓ input/ 有 {len(files)} 个文档: {', '.join(f.name for f in files)}")
    return issues


def check_history():
    issues = []
    hist = PROJ / "history"
    if not hist.is_dir():
        return ["history/ 目录不存在"]
    xlsx = hist / HISTORY_XLSX
    if not xlsx.exists():
        issues.append(f"缺少 history/{HISTORY_XLSX}")
    else:
        size_mb = xlsx.stat().st_size / 1024 / 1024
        print(f"  ✓ 埋点整合表已就绪 ({size_mb:.1f}MB)")
    subdirs = [d for d in hist.iterdir() if d.is_dir()]
    if subdirs:
        # 检查每个历史需求子目录是否有 docx
        ok, bad = 0, []
        for d in subdirs:
            has_docx = any(f.suffix.lower() == ".docx" for f in d.iterdir())
            if has_docx:
                ok += 1
            else:
                bad.append(d.name)
        print(f"  ✓ 历史需求: {ok} 个完整（含埋点设计 DOCX）")
        if bad:
            issues.append(f"以下历史需求缺少埋点设计 DOCX: {', '.join(bad[:5])}")
    else:
        issues.append("history/ 下无历史需求子目录，生成质量会受影响")
    return issues


def check_output():
    """检查 output/ 下已有的阶段产物，方便断点续跑。"""
    out = PROJ / "output"
    if not out.is_dir():
        return
    stages = {
        "analysis_result.json": "阶段一（需求分析）",
        "metrics_result.json": "阶段二（指标体系）",
        "tracking_result.json": "阶段三（埋点方案）",
    }
    found = []
    for fname, label in stages.items():
        if (out / fname).exists():
            found.append(label)
    if found:
        print(f"  ℹ 已有产物: {', '.join(found)}（可直接进入下一阶段）")


def main():
    fix = "--fix" in sys.argv
    print("=== BeatTrack 环境检查 ===\n")

    all_issues = []

    print("[目录结构]")
    all_issues += check_dirs(fix)
    if not all_issues:
        print("  ✓ 目录结构完整")

    print("\n[Python 依赖]")
    all_issues += check_deps(fix)
    if not any("依赖" in i for i in all_issues):
        print("  ✓ Python 依赖已就绪")

    print("\n[输入文档]")
    all_issues += check_input()

    print("\n[历史资料]")
    all_issues += check_history()

    print("\n[已有产物]")
    check_output()

    print()
    if all_issues:
        print(f"⚠ 发现 {len(all_issues)} 个问题:")
        for i, issue in enumerate(all_issues, 1):
            print(f"  {i}. {issue}")
        if not fix:
            print("\n提示: 运行 python check.py --fix 可自动修复部分问题")
        return 1
    else:
        print("✓ 全部检查通过，可以开始工作")
        return 0


if __name__ == "__main__":
    sys.exit(main())
