"""Synthetic generated records. Commands are inert tuples, never executed."""
from hashlib import sha256
from itertools import product

def digest(value):
    return sha256(value).hexdigest()

def render(source, argv):
    return source.upper() if argv[-1] == "upper" else source.lower()

SOURCE=b"Bee"
ARGV=("paper-generator", "upper")
TOOL="paper-1"
GOLD=digest(b"BEE")

def review(source, argv, tool, output):
    if None in (source,argv,tool,output):
        return "MISSING"
    if tool!=TOOL:
        return "TOOL"
    if digest(source)!=digest(SOURCE):
        return "SOURCE"
    if argv!=ARGV:
        return "COMMAND"
    if digest(output)!=GOLD or output!=render(source,argv):
        return "OUTPUT"
    return "MATCH"

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))

cases=(
    ((SOURCE,ARGV,TOOL,b"BEE"),"MATCH"),
    ((b"BEE",ARGV,TOOL,b"BEE"),"SOURCE"),
    ((SOURCE,ARGV+("upper",),TOOL,b"BEE"),"COMMAND"),
    ((SOURCE,ARGV,"paper-2",b"BEE"),"TOOL"),
    ((SOURCE,ARGV,TOOL,b"bee"),"OUTPUT"),
    ((SOURCE,ARGV,TOOL,None),"MISSING"),
)
for i,(inputs,wanted) in enumerate(cases,1):
    check(review(*inputs),wanted)
    print(i,wanted)

count=0
for source,argv,tool,out in product((None,b"Bee",b"BEE"),
                                    (None,ARGV,tuple(reversed(ARGV))),
                                    (None,TOOL,"paper-2"),(None,b"BEE",b"bee")):
    fields=(tool,source,argv,out)
    expected=(TOOL,SOURCE,ARGV,b"BEE")
    labels=("TOOL","SOURCE","COMMAND","OUTPUT")
    mismatches=[name for a,b,name in zip(fields,expected,labels) if a!=b]
    wanted="MISSING" if None in fields else next(iter(mismatches),"MATCH")
    check(review(source,argv,tool,out),wanted)
    count+=1
print(f"PASS {len(cases)} fixed, {count} independent")
