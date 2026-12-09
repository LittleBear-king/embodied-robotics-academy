#!/usr/bin/env python3
"""
Automated quality gate and baseline audit tool for embodied-robotics-academy.

Measures strict Han-Chinese prose length (matching deep/校验全栈扩展.py),
Mermaid diagrams (+ static syntax checks), SVG references, LaTeX formulas,
code blocks, Markdown tables, and spoken-math prose warnings.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

HAN_RE = re.compile(r"[\u3400-\u9fff]")
FENCE_RE = re.compile(r"(?ms)^ {0,3}([`~]{3,})([^\n]*)\n(.*?)^ {0,3}\1[ \t]*$")
LINK_OR_INLINE_RE = re.compile(r"!?\[[^\]\n]*\]\([^\n)]*\)|`[^`]*`")
TABLE_SEP_RE = re.compile(r"(?m)^\|[ \t]*:?-{2,}:?[ \t]*(?:\|[ \t]*:?-{2,}:?[ \t]*)+\|?[ \t]*$")
LATEX_BLOCK_RE = re.compile(r"\$\$[\s\S]+?\$\$")
LATEX_INLINE_RE = re.compile(r"\\\([^()\n]+?\\\)|\\\[[\s\S]+?\\\]|\$(?!\s)[^$\n]{1,180}(?<!\s)\$")
PROSE_MATH_RE = re.compile(
    r"(?:乘以?[一二三四五六七八九十零半两]|除以[一二三四五六七八九十零半两]|"
    r"[一二三四五六七八九十]分之[一二三四五六七八九十]|"
    r"平方(?:加|减)[一二三四五六七八九十零半两]|"
    r"保留[一二三四五六七八九十]除以|强度[一二三四五六七八九十]除以)"
)

MERMAID_VALID_HEADERS = (
    "flowchart",
    "graph",
    "sequenceDiagram",
    "stateDiagram",
    "stateDiagram-v2",
    "classDiagram",
    "erDiagram",
    "journey",
    "gantt",
    "pie",
    "gitGraph",
    "mindmap",
    "timeline",
    "quadrantChart",
    "xychart-beta",
    "requirementDiagram",
    "C4Context",
    "C4Container",
    "C4Component",
    "C4Dynamic",
    "C4Deployment",
    "sankey-beta",
    "block-beta",
    "packet-beta",
    "architecture-beta",
)

# Unquoted node label like id[text(extra)] in flowchart/graph often causes Mermaid parse errors
UNQUOTED_PAREN_NODE_RE = re.compile(r'(?<![\[/\\"\(])\b[A-Za-z0-9_.-]+\[[^"\[\]\n]*[()][^"\[\]\n]*\]')

NON_HAN_RE = re.compile(r"[^\u3400-\u9fff]+")

EXCLUDED_BASENAMES = {
    "README.md",
    "路线.md",
    "学习入口.md",
    "说明.md",
    "交付状态.md",
    "已验收正文索引.md",
    "进阶300课位路线.md",
    "00-百节路线.md",
    "00-百节目录.md",
    "00-课程路线.md",
    "RA-百节路线.md",
    "LMP-百节路线.md",
    "01-项目评审.md",
    "理想方案-ROS2解耦与分层验收.md",
    "实际源码审查-FaceOS-ROS2架构与实时性.md",
    "补充案例-小鸭轮滑摩擦的联合覆盖.md",
}

EXCLUDED_DIR_PARTS = {
    "drafts",
    "未发布草稿",
    "generated-example",
    "__pycache__",
    "G100_证据五卷",
    "examples",
    "实验",
    "机构换型验收",
    "架构时序台架",
}


def is_lesson_markdown(path: Path, root: Path) -> bool:
    if path.suffix.lower() != ".md":
        return False
    name = path.name
    if name in EXCLUDED_BASENAMES or name.startswith("00-"):
        return False
    if any(s in name for s in ("起步", "草稿", "首稿", "draft", "作品集摘要")):
        return False
    rel_parts = path.relative_to(root).parts
    dir_parts = rel_parts[:-1]
    if any(part in EXCLUDED_DIR_PARTS or part.endswith(("-练习", "-实验")) for part in dir_parts):
        return False
    if len(rel_parts) >= 2 and rel_parts[0] == "deep" and rel_parts[1] == "图解":
        return False
    return True


def count_han_prose_from_nofences(no_fences: str) -> int:
    """Count Han prose characters from fence-stripped markdown (matches deep/校验全栈扩展.py)."""
    t = "\n".join(
        line
        for line in no_fences.splitlines()
        if not line.lstrip().startswith("#") and "http://" not in line and "https://" not in line
    )
    t = LINK_OR_INLINE_RE.sub("", t)
    return len(NON_HAN_RE.sub("", t))


def count_han_prose(text: str) -> int:
    """Strictly match the Han-prose counting rule in deep/校验全栈扩展.py."""
    no_fences = re.sub(r"(?ms)^ {0,3}([`~]{3,})[^\n]*\n.*?^ {0,3}\1[^\n]*", "", text)
    return count_han_prose_from_nofences(no_fences)


def extract_fences(text: str) -> Tuple[List[Tuple[str, str]], List[str], str]:
    """Return (fences, warnings, text_without_fences) using a single regex pass."""
    fences: List[Tuple[str, str]] = []
    warnings: List[str] = []

    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in text.splitlines():
        stripped = line.lstrip(" ")
        if len(line) - len(stripped) <= 3:
            if stripped.startswith(("```", "~~~")):
                m = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)
                if m:
                    marker, rest = m.group(1), m.group(2).strip()
                    if not in_fence:
                        in_fence = True
                        fence_char = marker[0]
                        fence_len = len(marker)
                    elif marker[0] == fence_char and len(marker) >= fence_len and not rest:
                        in_fence = False
                        fence_char = ""
                        fence_len = 0
    if in_fence:
        warnings.append("存在未闭合的代码/Mermaid围栏块 (```)")

    parts: List[str] = []
    last = 0
    for m in FENCE_RE.finditer(text):
        parts.append(text[last:m.start()])
        last = m.end()
        lang = m.group(2).strip().split()[0].lower() if m.group(2).strip() else ""
        body = m.group(3)
        fences.append((lang, body))
    parts.append(text[last:])
    no_fences = "".join(parts)

    return fences, warnings, no_fences


def check_mermaid_block(idx: int, body: str) -> List[str]:
    issues: List[str] = []
    lines = []
    for raw in body.splitlines():
        s = raw.strip()
        if not s or s.startswith("%%"):
            continue
        lines.append(s)

    if not lines:
        issues.append(f"Mermaid #{idx}: 图内容为空")
        return issues

    first = lines[0]
    if first.startswith("---"):
        header_found = False
        for s in lines[1:]:
            if s == "---":
                continue
            if any(s.startswith(h) for h in MERMAID_VALID_HEADERS):
                header_found = True
                break
        if not header_found:
            issues.append(f"Mermaid #{idx}: 未找到合法图类型声明")
    elif not any(first.startswith(h) for h in MERMAID_VALID_HEADERS):
        issues.append(f"Mermaid #{idx}: 首行图类型 '{first[:32]}' 不在常见支持列表中")

    is_flow = any(l.startswith(("flowchart", "graph")) for l in lines[:5])
    if is_flow:
        for line in lines:
            if line.startswith(("subgraph ", "style ", "classDef ", "linkStyle ", "click ")):
                continue
            for m in UNQUOTED_PAREN_NODE_RE.finditer(line):
                snippet = m.group(0)
                issues.append(
                    f"Mermaid #{idx}: 节点 '{snippet}' 含括号却未加英文双引号，建议改为 id[\"...\"]"
                )
                break
            if len(issues) >= 3:
                break

    return issues


def analyze_file(path: Path) -> Dict[str, object]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    fences, fence_warnings, no_fences = extract_fences(text)
    han_prose = count_han_prose_from_nofences(no_fences)

    mermaid_blocks = [body for lang, body in fences if lang == "mermaid"]
    code_blocks = sum(1 for lang, _ in fences if lang != "mermaid")

    mermaid_warnings: List[str] = list(fence_warnings)
    for idx, body in enumerate(mermaid_blocks, start=1):
        mermaid_warnings.extend(check_mermaid_block(idx, body))

    svg_count = len(re.findall(r"\.svg\b|<svg\b", text, re.IGNORECASE))

    latex_blocks = len(LATEX_BLOCK_RE.findall(no_fences))
    no_block_latex = LATEX_BLOCK_RE.sub("", no_fences)
    latex_inlines = len(LATEX_INLINE_RE.findall(no_block_latex))
    latex_count = latex_blocks + latex_inlines

    table_count = len(TABLE_SEP_RE.findall(no_fences))
    prose_math_hits = PROSE_MATH_RE.findall(no_fences)
    prose_math_warning = bool(prose_math_hits) and latex_count == 0

    return {
        "path": path,
        "han_prose": han_prose,
        "mermaid_count": len(mermaid_blocks),
        "mermaid_warnings": mermaid_warnings,
        "svg_count": svg_count,
        "latex_count": latex_count,
        "code_blocks": code_blocks,
        "table_count": table_count,
        "prose_math_warning": prose_math_warning,
        "prose_math_samples": prose_math_hits[:3],
    }


def track_bucket(path: Path, root: Path) -> str:
    rel = path.relative_to(root)
    parts = rel.parts
    if parts[0] == "deep":
        if len(parts) >= 3 and parts[2] == "进阶补充":
            return f"deep/{parts[1]}/进阶补充"
        return f"deep/{parts[1]}"
    if parts[0] == "curriculum" and len(parts) >= 3:
        if parts[1] == "academy" and parts[2] == "20-嵌入式六大专线" and len(parts) >= 4:
            return f"curriculum/academy/20-嵌入式六大专线/{parts[3]}"
        if len(parts) >= 4 and parts[3] == "进阶补充":
            return f"curriculum/{parts[1]}/{parts[2]}/进阶补充"
        return f"curriculum/{parts[1]}/{parts[2]}"
    return parts[0]


def collect_files(targets: List[Path], root: Path) -> List[Path]:
    files: List[Path] = []
    for t in targets:
        if t.is_file():
            files.append(t)
        elif t.is_dir():
            for p in sorted(t.rglob("*.md")):
                if is_lesson_markdown(p, root):
                    files.append(p)
    return files


def print_summary(results: List[Dict[str, object]], root: Path) -> int:
    grouped: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for r in results:
        grouped[track_bucket(r["path"], root)].append(r)

    header = (
        f"{'方向目录':44s} | {'篇数':>4s} | {'汉字>=10k':>9s} | "
        f"{'含图(>=1)':>9s} | {'Mermaid>=2':>10s} | {'LaTeX':>8s} | {'表格':>8s} | {'领军达标':>9s}"
    )
    print(header)
    print("-" * len(header))

    tot_n = tot_han = tot_any_diag = tot_m2 = tot_latex = tot_table = tot_world = 0
    for bucket in sorted(grouped):
        items = grouped[bucket]
        n = len(items)
        han_ok = sum(1 for x in items if x["han_prose"] >= 10000)
        any_diag = sum(1 for x in items if x["mermaid_count"] >= 1 or x["svg_count"] >= 1)
        m2_ok = sum(1 for x in items if x["mermaid_count"] >= 2 and not x["mermaid_warnings"])
        latex_ok = sum(1 for x in items if x["latex_count"] >= 1)
        table_ok = sum(1 for x in items if x["table_count"] >= 1)
        world_ok = sum(
            1
            for x in items
            if x["han_prose"] >= 10000
            and x["mermaid_count"] >= 2
            and not x["mermaid_warnings"]
            and x["table_count"] >= 1
            and not x["prose_math_warning"]
        )
        tot_n += n
        tot_han += han_ok
        tot_any_diag += any_diag
        tot_m2 += m2_ok
        tot_latex += latex_ok
        tot_table += table_ok
        tot_world += world_ok

        print(
            f"{bucket:44s} | {n:4d} | {han_ok:4d}/{n:<4d} | "
            f"{any_diag:4d}/{n:<4d} | {m2_ok:4d}/{n:<5d} | "
            f"{latex_ok:3d}/{n:<4d} | {table_ok:3d}/{n:<4d} | {world_ok:4d}/{n:<4d}"
        )

    print("-" * len(header))
    print(
        f"{'总计':44s} | {tot_n:4d} | {tot_han:4d}/{tot_n:<4d} | "
        f"{tot_any_diag:4d}/{tot_n:<4d} | {tot_m2:4d}/{tot_n:<5d} | "
        f"{tot_latex:3d}/{tot_n:<4d} | {tot_table:3d}/{tot_n:<4d} | {tot_world:4d}/{tot_n:<4d}"
    )
    return 0


def check_batch(files: List[Path], root: Path) -> int:
    if not files:
        print("错误: 未提供任何待检查的 Markdown 文件", file=sys.stderr)
        return 2

    failed = 0
    for f in files:
        if not f.is_file():
            print(f"[FAIL] 文件不存在: {f}")
            failed += 1
            continue

        r = analyze_file(f)
        rel = f.resolve().relative_to(root.resolve()) if f.resolve().is_relative_to(root.resolve()) else f
        errors: List[str] = []
        advisories: List[str] = []

        if r["han_prose"] < 10000:
            errors.append(
                f"严格正文汉字仅 {r['han_prose']} (< 10,000)，请扩充深入原理/工程对比/故障分析（勿用代码块凑字数）"
            )
        if r["mermaid_count"] < 2:
            errors.append(
                f"Mermaid 图仅 {r['mermaid_count']} 张 (< 2)，请补充开篇总览图、核心链路/状态机图或故障排查决策树"
            )
        for w in r["mermaid_warnings"]:
            errors.append(f"Mermaid 语法告警: {w}")

        if r["prose_math_warning"]:
            advisories.append(
                f"检测到纯中文拼读公式 {r['prose_math_samples']} 且全文无 LaTeX，请改写为规范 $$...$$ / \\(...\\)"
            )
        if r["latex_count"] == 0:
            advisories.append("未检测到 LaTeX 公式（如涉及数学推导或参数定义，请使用规范 LaTeX）")
        if r["table_count"] == 0:
            advisories.append("未检测到 Markdown 对比/参数表格，建议至少补充 1 份结构化对比或验收标准表")
        if r["code_blocks"] == 0:
            advisories.append("未检测到可复现代码或验证命令块")

        status = "PASS" if not errors else "FAIL"
        if errors:
            failed += 1
        print(
            f"[{status}] {rel} | 严格汉字={r['han_prose']} | Mermaid={r['mermaid_count']} | "
            f"SVG={r['svg_count']} | LaTeX={r['latex_count']} | 表格={r['table_count']} | 代码块={r['code_blocks']}"
        )
        for e in errors:
            print(f"   - [阻塞] {e}")
        for a in advisories:
            print(f"   - [建议] {a}")

    print(f"\n门禁汇总: 共检查 {len(files)} 篇，通过 {len(files) - failed} 篇，未通过 {failed} 篇。")
    return 1 if failed > 0 else 0


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Audit and gate embodied-robotics-academy lesson quality."
    )
    parser.add_argument(
        "--path",
        nargs="*",
        default=None,
        help="File(s) or directory(ies) to scan (defaults to deep/ and curriculum/).",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Print summary table grouped by curriculum track.",
    )
    parser.add_argument(
        "--check-batch",
        nargs="+",
        metavar="FILE",
        help="Run strict quality gate on a batch of files; exit non-zero if any fails.",
    )
    args = parser.parse_args()

    if args.check_batch:
        batch_paths = [
            Path(p) if Path(p).is_absolute() else (repo_root / p)
            for p in args.check_batch
        ]
        return check_batch(batch_paths, repo_root)

    if args.path:
        targets = [
            Path(p) if Path(p).is_absolute() else (repo_root / p)
            for p in args.path
        ]
    else:
        targets = [repo_root / "deep", repo_root / "curriculum"]

    files = collect_files(targets, repo_root)
    results = [analyze_file(f) for f in files]

    if args.summary or not args.check_batch:
        return print_summary(results, repo_root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
