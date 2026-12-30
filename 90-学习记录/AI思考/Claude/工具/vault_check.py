"""笔记库约定检查（只读）。

用法：python -I AI思考/Claude/工具/vault_check.py [模块目录...]
检查项：断链、首行 H1 与文件名重复、缺「小结」、篇幅过薄、同篇重复链接、
链接写法依赖同名兜底（相对路径解析不到、靠全库唯一文件名才找到）。
"""
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKIP = {".git", ".obsidian", ".cursor", "AI思考"}
LINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
FENCE = re.compile(r"```.*?```", re.S)
THIN = 1200  # 正文字符数下限（总览/索引不查）


def notes(scope):
    for p in sorted(ROOT.rglob("*.md")):
        rel = p.relative_to(ROOT)
        if rel.parts[0] in SKIP:
            continue
        if scope and not any(rel.as_posix().startswith(s.replace("\\", "/").rstrip("/")) for s in scope):
            continue
        yield p


def resolve(src, target):
    """返回 (是否存在, 是否靠同名兜底)。"""
    t = target.strip()
    if not t.endswith(".md"):
        t += ".md"
    if (src.parent / t).resolve().exists() or (ROOT / t).exists():
        return True, False
    name = Path(t).name
    hits = [p for p in ROOT.rglob(name) if p.relative_to(ROOT).parts[0] not in SKIP]
    # Obsidian 支持「路径后缀」匹配
    suffix = [p for p in hits if str(p.as_posix()).endswith(Path(t).as_posix())]
    return bool(suffix), bool(suffix)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    scope = sys.argv[1:]
    report = {k: [] for k in ("断链", "H1重复", "缺小结", "过薄", "同篇重复链接", "同名兜底")}
    for p in notes(scope):
        rel = p.relative_to(ROOT).as_posix()
        text = p.read_text(encoding="utf-8-sig", errors="ignore")
        body = FENCE.sub("", text)
        is_index = p.stem.startswith("00-") or p.stem in ("README",)

        first = text.lstrip().split("\n", 1)[0].strip()
        if first.startswith("# "):
            title = first[2:].strip()
            stem = re.sub(r"^\d+-", "", p.stem)
            if title in (p.stem, stem) or title in p.stem:
                report["H1重复"].append(rel)

        if not is_index:
            if not re.search(r"^#+\s*(\d+[.)、]\s*)?小结", body, re.M):
                report["缺小结"].append(rel)
            size = len(re.sub(r"\s", "", body))
            if size < THIN:
                report["过薄"].append(f"{rel} ({size})")

        links = LINK.findall(body)
        nav = set(re.findall(r"(?:上一篇|下一篇|返回)[^\n]*?\[\[([^\]|#]+)", body))
        for tgt, n in Counter(links).items():
            if n > 1 and tgt not in nav:
                report["同篇重复链接"].append(f"{rel} -> {tgt} ×{n}")
        for tgt in set(links):
            ok, fallback = resolve(p, tgt)
            if not ok:
                report["断链"].append(f"{rel} -> {tgt}")
            elif fallback:
                report["同名兜底"].append(f"{rel} -> {tgt}")

    for k, v in report.items():
        print(f"\n## {k}（{len(v)}）")
        for line in v:
            print("-", line)


if __name__ == "__main__":
    main()
