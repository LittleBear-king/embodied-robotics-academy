"""Format check only: this cannot validate evidence or transfer."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
SECTIONS = ("观察", "方法", "适用前提", "不可外推", "后续验证")
HAN = re.compile(r"[\u3400-\u9fff]")

def lint(text):
    parts = {}
    problems = []
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:]
            if current in parts:
                problems.append("duplicate:" + current)
            parts.setdefault(current, [])
        elif current:
            parts[current].append(line)
    for name in SECTIONS:
        if name not in parts:
            problems.append("missing:" + name)
        elif not HAN.search("".join(parts[name])):
            problems.append("empty:" + name)
    han = len(HAN.findall("".join(line for lines in parts.values() for line in lines)))
    if not 250 <= han <= 550:
        problems.append("outside_teaching_length")
    return {"han": han, "format_ok": not problems, "problems": problems,
            "evidence_verified": False, "transfer_approved": False}

if __name__ == "__main__":
    print(lint((ROOT / "一页技术发现.md").read_text(encoding="utf-8")))
