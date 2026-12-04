"""Native static audit of two harmless host objects; never executes products."""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

def need(condition, details):
    if not condition:
        raise AssertionError(details)

def run(*argv, allow=False):
    r=subprocess.run(argv, text=True, capture_output=True,
                     env={**os.environ,"LC_ALL":"C"},check=False)
    if not allow:
        need(r.returncode==0,(argv,r.stderr))
    return r

for tool in ("gcc","ar","ld","nm"):
    if not shutil.which(tool):
        raise SystemExit(f"missing local lab tool: {tool}")
with tempfile.TemporaryDirectory(prefix="df013-") as temp:
    os.chdir(temp)
    Path("use.c").write_text("extern int lesson_value(void);\nint main(void){return lesson_value();}\n")
    for file,number in (("red",17),("blue",29)):
        Path(file+".c").write_text(f"int lesson_value(void){{return {number};}}\n")
    for file in ("use","red","blue"):
        run("gcc","-c",file+".c","-o",file+".o")
    for file in ("red","blue"):
        run("ar","rcs","lib"+file+".a",file+".o")
    for first,second in (("red","blue"),("blue","red")):
        run("gcc","use.o","lib"+first+".a","lib"+second+".a",
            "-Wl,-Map,result.map","-o","demo")
        mapping=Path("result.map").read_text()
        needle=rf"lib{first}\.a\({first}\.o\)\s+use\.o \(lesson_value\)"
        need(re.search(needle,mapping) is not None,mapping)
        need(f"lib{second}.a({second}.o)" not in mapping,mapping)
        need(any(line.endswith(" T lesson_value") for line in run("nm","demo").stdout.splitlines()),
             "missing definition")
        print("provider",first,"second-not-extracted",second)
    bad=run("gcc","libred.a","libblue.a","use.o","-Wl,-Map,bad.map","-o","bad",allow=True)
    need(bad.returncode != 0 and "undefined reference" in bad.stderr and "lesson_value" in bad.stderr and not Path("bad").exists(),
         bad.stderr)
    print("archives-before-demand unresolved")
    duplicate=run("gcc","use.o","red.o","blue.o","-o","duplicate",allow=True)
    need(duplicate.returncode != 0 and "multiple definition" in duplicate.stderr and "lesson_value" in duplicate.stderr
         and not Path("duplicate").exists(),duplicate.stderr)
    print("direct-objects duplicate")
print("PASS 4 independent map and failure expectations")
