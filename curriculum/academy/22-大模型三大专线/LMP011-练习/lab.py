"""smaps-like data schema and a private synthetic mapping demo."""
from tempfile import TemporaryFile
import argparse,json,mmap,os,re
HEADER=re.compile(r"^([0-9a-f]+)-([0-9a-f]+) (\S+) \S+ \S+ \d+(?:\s+(.*))?$")
FIELD=re.compile(r"^(Size|Rss|Pss|Anonymous|Private_Dirty):\s+(\d+) kB$")

def parse(text):
    rows=[]; row=None
    for line in text.splitlines():
        h=HEADER.match(line)
        if h:
            if row is not None: rows.append(row)
            a,b,flags,path=h.groups()
            row=dict(lo=int(a,16),hi=int(b,16),flags=flags,name=path or "")
        elif row is not None and (v:=FIELD.match(line)):
            row[v[1]]=int(v[2])
    if row is not None: rows.append(row)
    return rows

FIXTURE="""1000-5000 r--p 00000000 00:01 3 /toy weights
Size: 16 kB
Rss: 8 kB
Pss: 4 kB
Anonymous: 0 kB
Private_Dirty: 0 kB
5000-9000 rw-p 00000000 00:00 0
Size: 16 kB
Rss: 12 kB
Pss: 12 kB
Anonymous: 12 kB
Private_Dirty: 12 kB
9000-a000 rw-p 00000000 00:01 4 /toy copied
Size: 4 kB
Rss: 4 kB
Pss: 4 kB
Anonymous: 4 kB
Private_Dirty: 4 kB
"""
def totals(rows):
    fields=("Size","Rss","Pss","Anonymous","Private_Dirty")
    return {k:sum(r[k] for r in rows) if all(k in r for r in rows) else None for k in fields}

def demonstration():
    # No process except this lab and no pre-existing file is read.
    page=mmap.PAGESIZE
    def snap():
        with open("/proc/self/smaps",encoding="utf-8",errors="replace") as f:
            rows=parse(f.read())
        return rows
    with TemporaryFile() as f:
        f.write(b"x"*(8*page)); f.flush()
        with mmap.mmap(f.fileno(),8*page,access=mmap.ACCESS_COPY) as mem:
            name=os.readlink(f"/proc/self/fd/{f.fileno()}")
            def view():
                r=[x for x in snap() if x["name"]==name and x["Size"]==8*page//1024]
                if len(r)!=1: raise RuntimeError("cannot identify private lab mapping")
                return totals(r)
            before=view()
            _=[mem[i] for i in range(0,len(mem),page)]
            after_read=view()
            for i in range(0,len(mem),page):mem[i]=42
            after_write=view()
            return dict(page_bytes=page,before=before,after_read=after_read,after_write=after_write)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--live",action="store_true"); a=p.parse_args()
    rows=parse(FIXTURE)
    print(json.dumps(demonstration() if a.live else dict(rows=rows,totals=totals(rows)),indent=2))
