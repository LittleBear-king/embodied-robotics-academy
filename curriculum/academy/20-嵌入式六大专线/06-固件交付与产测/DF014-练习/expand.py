"""Native preprocessing on a harmless synthetic translation unit; no project I/O."""
import os
import shutil
import subprocess
from itertools import product

SOURCE = """
#if defined(LESSON_F)
present yes
#else
present no
#endif
#if LESSON_F
branch color
#else
branch plain
#endif
#ifndef LESSON_F
#define LESSON_F 0
#endif
effective LESSON_F
"""

def observe(flags):
    env = {**os.environ, "LC_ALL": "C"}
    r = subprocess.run(["gcc", "-E", "-P", "-nostdinc", "-x", "c", *flags, "-"],
                       input=SOURCE, capture_output=True, text=True, check=True, env=env)
    rows = [line.split() for line in r.stdout.splitlines() if line.strip()]
    if [row[0] for row in rows] != ["present", "branch", "effective"]:
        raise AssertionError(r.stdout)
    return tuple(v for _, v in rows)

def check(actual, expected):
    if actual != expected:
        raise AssertionError((actual, expected))

if not shutil.which("gcc"):
    raise SystemExit("GCC required")
off, zero, one = "-ULESSON_F", "-DLESSON_F=0", "-DLESSON_F=1"
fixtures = (
    ((), ("no","plain","0")),
    ((zero,), ("yes","plain","0")),
    ((one,), ("yes","color","1")),
    ((one,off), ("no","plain","0")),
    ((off,one), ("yes","color","1")),
    (("-DLESSON_F",), ("yes","color","1")),
)
for i,(flags,want) in enumerate(fixtures,1):
    check(observe(flags),want)
    print(i,*want)

count=0
params = {
    off: ("no","plain","0"),
    zero: ("yes","plain","0"),
    one: ("yes","color","1"),
}
for n in range(1,4):
    for flags in product(params,repeat=n):
        check(observe(flags), params[flags[-1]])
        count+=1
print(f"PASS {len(fixtures)} fixed, {count} independent")
