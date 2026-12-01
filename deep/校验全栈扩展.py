#!/usr/bin/env python3
"""Report chapter outline count and prose threshold, separately from lab verification."""
from pathlib import Path
import re
import sys

root=Path(__file__).resolve().parent
tracks={
    "K":"07-机械工程","R":"08-机器人系统集成与交付","P":"09-感知定位与导航",
    "C":"10-现代控制与机器人控制","N":"11-机器人数学基础",
    "T":"12-机器人测试与验证","F":"13-量产与制造工程",
    "J":"14-2804关节模组设计","G":"15-电机本体设计",
}

strict_markdown = "--strict-markdown" in sys.argv
if strict_markdown:
    try:
        from markdown_it import MarkdownIt
    except ImportError:
        raise SystemExit("--strict-markdown 需要环境已有 markdown-it-py")
    markdown = MarkdownIt("commonmark")

def remove_markup_blocks(text):
    lines=text.splitlines()
    for token in markdown.parse(text):
        if token.map and token.type in ("heading_open","fence","code_block"):
            start,end=token.map
            lines[start:end]=[""]*(end-start)
    return "\n".join(lines)

def han(text):
    if strict_markdown: text=remove_markup_blocks(text)
    t=re.sub(r"(?ms)^ {0,3}([`~]{3,})[^\n]*\n.*?^ {0,3}\1[^\n]*","",text)
    t="\n".join(x for x in t.splitlines() if not x.lstrip().startswith("#") and not re.search(r"https?://",x))
    t=re.sub(r"!?\[[^\]\n]*\]\([^\n)]*\)|`[^`]*`","",t)
    return len(re.findall(r"[\u3400-\u9fff]",t))

outline_total=body_total=0
index_sections=[]
for prefix, dirname in tracks.items():
    d=root/dirname
    p=d/"路线.md"
    if not p.is_file():
        print(f"{prefix}: 课纲未发布")
        continue
    ids=re.findall(r"^\|\s*(?:\*\*)?"+prefix+r"(\d{3})(?!\d)",p.read_text(),re.M)
    assert ids==[f"{i:03}" for i in range(1,101)],(dirname,len(ids))
    outline_total+=len(ids)
    good,bad={},{}
    for f in sorted(d.glob("*.md")):
        m=re.match(prefix+r"(\d{3})[-_]",f.name)
        if not m or "作品集摘要" in f.name: continue
        key=m.group(1)
        assert key in ids,(f,key)
        n=han(f.read_text())
        if n>=10000 and not any(s in f.name for s in ("起步","草稿","首稿","draft")):
            assert key not in good,(f,key)
            good[key]=(f,n)
        else: bad[f.stem]=n
    body_total+=len(good)
    sections=[f"## {prefix} {dirname[3:]}","",
              f"[100 节课纲]({dirname}/路线.md) · 正文达篇幅门槛：{len(good)}/100",""]
    for f,n in good.values():
        link=f.relative_to(root).as_posix().translate(str.maketrans({c: f"%{ord(c):02X}" for c in " %()[]#?"+chr(92)}))
        sections.append(f"- [{f.stem}]({link})：{n:,} 个正文汉字")
    index_sections.append("\n".join(sections))

    print(f"{prefix}: {len(ids)}/100 课纲；{len(good)}/100 达篇幅且未标草稿；另有 {len(bad)} 份起步稿或未达标")
    if bad: print("  ", "；".join(f"{x} ({v})" for x,v in bad.items()))
total=100*len(tracks)
print(f"合计：{outline_total}/{total} 课纲，{body_total}/{total} 达正文篇幅且未标草稿。实操需另核。")

if "--write-index" in sys.argv:
    path=root/"00-新增正文入口.md"
    intro=("# 新增课程正文入口\n\n"
           f"本次扫描：{outline_total}/{total} 节课纲，{body_total}/{total} 篇正文达到篇幅且未标草稿。"
           "自动统计只核正文长度，不代替内容和实操复核。短稿不列入。\n\n"
           "用校验脚本的 --write-index 选项更新本页。\n\n")
    if strict_markdown:
        intro+="本页采用严格 Markdown 计数（排除 Markdown 标题、围栏代码及缩进代码）。可用 --strict-markdown --write-index 重建。\n\n"
    path.write_text(intro+"\n\n".join(index_sections)+"\n",encoding="utf-8")
