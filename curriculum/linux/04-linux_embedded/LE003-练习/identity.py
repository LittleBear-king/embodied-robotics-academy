"""读取导出的只读样本，不访问 /sys 或 /proc，不推断物理硬件。"""
from pathlib import Path
import re
def strings(p):
    if not p.exists(): return None
    b=p.read_bytes()
    if not b or not b.endswith(b'\0'): raise ValueError(f"{p.name}: 属性未以 NUL 结束")
    return [x.decode("utf-8") for x in b[:-1].split(b'\0')]
def summarize(d):
    d=Path(d); p=d/"os-release"; os={}
    if p.exists():
        for line in p.read_text().splitlines():
            m=re.fullmatch(r'([A-Z_]+)="?([a-zA-Z0-9 ._-]+)"?',line)
            if m: os[m[1]]=m[2]
    return {"设备树自报板名":strings(d/"model"),"兼容顺序":strings(d/"compatible"),
            "样本发行版":os.get("ID"),"版本标记":os.get("VERSION_ID"),
            "实物板号":None,"运行中内核":None,"整镜像哈希":None}
if __name__=="__main__":
    import sys,json
    print(json.dumps(summarize(sys.argv[1]),ensure_ascii=False,indent=2))
