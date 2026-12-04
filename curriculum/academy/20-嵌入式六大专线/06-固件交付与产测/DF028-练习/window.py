"""Paper-only virtual window and inert 2804 scenario labels. No device I/O."""
from itertools import product

WINDOW=frozenset((4,5,6,7))

def decision(t, generation, healthy, data):
    if t<4:
        return "EARLY"
    if t>=8:
        return "TIMEOUT"
    if generation!=2 or healthy!="verified" or data!="verified":
        return "HOLD"
    return "PAPER_CONFIRMED"

def recovery(confirmed, visible):
    image="new" if confirmed else "old"
    required="v2" if confirmed else "v1"
    return image, required if required in visible else "unreadable"

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))

timed=(
    ((3,2,"verified","verified"),"EARLY"),
    ((4,2,"verified","verified"),"PAPER_CONFIRMED"),
    ((7,2,"verified","verified"),"PAPER_CONFIRMED"),
    ((8,2,"verified","verified"),"TIMEOUT"),
    ((7,1,"verified","verified"),"HOLD"),
    ((7,2,"verified","unknown"),"HOLD"),
)
for i,(args,wanted) in enumerate(timed,1):
    check(decision(*args),wanted)
    print("window",i,wanted)

views=(
    ("overwrite-unconfirmed",7,1,"verified","verified",("v2",),("old","unreadable")),
    ("staged-half",7,2,"verified","unknown",("v1","partial-v2"),("old","v1")),
    ("staged-complete-unconfirmed",8,2,"verified","verified",("v1","v2"),("old","v1")),
    ("staged-confirmed",7,2,"verified","verified",("v1","v2"),("new","v2")),
)
for name,t,g,h,d,visible,wanted in views:
    check(recovery(decision(t,g,h,d)=="PAPER_CONFIRMED",visible),wanted)
    print("2804-paper",name,*wanted)

# A one-way documentation comparison, not a CRC implementation.
def crc_evidence(reader, record):
    if (reader,record)==("new-policy","old-no-data-crc"):
        return "DOCUMENTED_INVALID"
    return "UNPROVEN"

check(crc_evidence("new-policy","old-no-data-crc"),"DOCUMENTED_INVALID")
check(crc_evidence("old-policy","new-with-data-crc"),"UNPROVEN")
print("crc-policy DOCUMENTED_INVALID reverse-UNPROVEN")

count=0
for t,g,h,d in product(range(2,11),(1,2),("verified","unknown"),("verified","unknown")):
    valid={(s,2,"verified","verified") for s in WINDOW}
    oracle = ("PAPER_CONFIRMED" if (t,g,h,d) in valid else
              {2:"EARLY",3:"EARLY",8:"TIMEOUT",9:"TIMEOUT",10:"TIMEOUT"}.get(t,"HOLD"))
    check(decision(t,g,h,d),oracle)
    count+=1
print(f"PASS {len(timed)+len(views)+2} fixed, {count} independent")
