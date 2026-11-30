"""Index completed chapters using the documented Han-prose minimum, not filenames alone."""
from pathlib import Path
from urllib.parse import unquote
import re

root=Path(__file__).resolve().parent
parts="AELHDM"

def local_link(path):
    return str(path).replace(" ", "%20")

def prose(text):
    without_fences=re.sub(r"(?ms)^\s*[`~]{3}[^\n]*\n.*?^\s*[`~]{3}[^\n]*","",text)
    clean="\n".join(line for line in without_fences.splitlines()
                    if not line.lstrip().startswith("#") and not re.search(r"https?://",line))
    clean=re.sub(r"!?\[[^\]\n]*\]\([^\n)]*\)","",clean)
    return len(re.findall(r"[\u3400-\u9fff]",re.sub(r"`[^`]*`","",clean)))

scanned={}
for roadmap in sorted(root.glob("0[1-6]-*/路线.md")):
    s=roadmap.read_text()
    prefix=re.search(r"\b([AELHDM])001\b",s)[1]
    assert prefix not in scanned and prefix in parts
    assert [int(x) for x in re.findall(r"^\|\s*"+prefix+r"(\d{3})\b",s,re.M)]==list(range(1,101))
    qualified={}
    seen=set()
    for f in sorted(roadmap.parent.glob(prefix+"[0-9][0-9][0-9]-*.md")):
        n=int(f.stem[1:4]); assert 1<=n<=100 and n not in seen
        seen.add(n)
        cnt=prose(f.read_text())
        if cnt>=10000:
            qualified[n]=(f,cnt)
        else:
            print("未达正文最低字数，未收入索引:",f.name,cnt)
    last=0
    while last+1 in qualified:last+=1
    scanned[prefix]=(roadmap,s,qualified,last)
assert set(scanned)==set(parts)
guide=root/"00-总入口.md"
index=guide.read_text()
for prefix,(path,r,qualified,last) in scanned.items():
    end="\n\n## 已写正文\n\n"
    for n in range(1,last+1):
        f,c=qualified[n]
        end+=f"- [{f.stem}]({local_link(f.name)})：严格正文 {c} 个汉字\n"
    ready_ahead=[i for i in sorted(qualified) if i>last]
    if ready_ahead:
        end+="\n### 已完成但先修章节尚未补齐\n\n"
        for i in ready_ahead:
            f,c=qualified[i]
            end+=f"- [{f.stem}]({local_link(f.name)})：严格正文 {c} 个汉字\n"
    end+=f"\n本路线连续正文截至 {prefix}{last:03d}；未列出的章节仍未达交付门槛。索引校验的是篇幅和文件链接，实验结果见各课。\n"
    path.write_text(r.split("\n## 已写正文",1)[0].rstrip()+end)
    firstcell=f"| {prefix}001–{prefix}100 |"
    lines=index.splitlines()
    n,=[i for i,l in enumerate(lines) if l.startswith(firstcell)]
    cells=lines[n].strip("|").split("|")
    links="、".join(f"[{prefix}{i:03d}{'（先修待补）' if i>last else ''}]({local_link(qualified[i][0].relative_to(root))})" for i in sorted(qualified))
    lines[n]=f"{firstcell} {cells[1].strip()} | {links} |"
    index="\n".join(lines)+"\n"
total=sum(len(x[2]) for x in scanned.values())
status="；".join(f"{k}001–{k}{scanned[k][3]:03d}" for k in parts)
index,count=re.subn(r"600 条路线均已写出，[^。]+。",f"600 条路线均已写出，当前实际正文 {total} 篇，连续章节为 {status}；标「先修待补」者已有正文，其前置课尚未写完。",index,count=1)
assert count==1
guide.write_text(index)
for md in [guide,*[x[0] for x in scanned.values()]]:
    for link in re.findall(r"\]\(([^ )]+\.md)\)",md.read_text()):
        if "://" not in link: assert (md.parent/unquote(link)).is_file(), (md,link)
print("600 课路线；达到正文门槛",total,"；连续章节",status)
for prefix,(_,_,qs,last) in scanned.items():
    if extra:=[i for i in sorted(qs) if i>last]:
        print("已完成、先修待补:",",".join(f"{prefix}{i:03d}" for i in extra))
