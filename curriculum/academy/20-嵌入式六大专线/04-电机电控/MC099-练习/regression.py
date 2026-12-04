"""Synthetic candidate receipts; no source-tree or device operations."""
from hashlib import sha256
from itertools import product

def digest(payload):
    return sha256(payload).hexdigest()

BASE=(digest(b"fixed-input"), "frozen-rule", ("unmeasured-physical",), 7)

def inspect(receipt):
    source,rule,gaps,result=receipt
    if source!=BASE[0] or rule!=BASE[1]:
        return "INCOMPARABLE"
    if gaps is None:
        return "INCOMPLETE"
    if "unmeasured-physical" not in gaps:
        return "GAP_LOST"
    if result is None:
        return "INCOMPLETE"
    return "SAME_MODEL_RESULT" if result==BASE[3] else "CHANGED_MODEL_RESULT"

samples=(
    (BASE,"SAME_MODEL_RESULT"),
    ((BASE[0],BASE[1],BASE[2],8),"CHANGED_MODEL_RESULT"),
    ((digest(b"fixed-Input"),*BASE[1:]),"INCOMPARABLE"),
    ((BASE[0],"new-rule",BASE[2],7),"INCOMPARABLE"),
    ((BASE[0],BASE[1],(),7),"GAP_LOST"),
    ((BASE[0],BASE[1],None,7),"INCOMPLETE"),
    ((BASE[0],BASE[1],BASE[2],None),"INCOMPLETE"),
    ((BASE[0],BASE[1],BASE[2]+("coverage-pending",),7),"SAME_MODEL_RESULT"),
)

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))
for index,(values,want) in enumerate(samples,1):
    check(inspect(values),want)
    print(index,want)
count=0
for match_bytes, match_rule, has_record, retains, result in product(
        (False,True),(False,True),(False,True),(False,True),(None,6,7,8)):
    gaps=BASE[2] if retains else ()
    filters=(
      (0,not (match_bytes and match_rule),"INCOMPARABLE"),
      (1,not has_record,"INCOMPLETE"),
      (2,not retains,"GAP_LOST"),
      (3,result is None,"INCOMPLETE"),
      (4,result==7,"SAME_MODEL_RESULT"),
      (5,True,"CHANGED_MODEL_RESULT"))
    fixture=(BASE[0] if match_bytes else digest(b"other"),
             BASE[1] if match_rule else "else", gaps if has_record else None,result)
    truth=min((k,out) for k,applicable,out in filters if applicable)[1]
    check(inspect(fixture),truth)
    count+=1
print(f"PASS {len(samples)} fixed, {count} independent")
