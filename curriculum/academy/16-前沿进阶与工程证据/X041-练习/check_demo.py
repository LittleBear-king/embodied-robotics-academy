import json
import sys
from pathlib import Path

def expected(train,test,stations,rooms,families,fully,plan,missing,rate,bounds):
    return dict(train=train.split(),test=test.split(),
                shared=dict(station=stations.split(),room=rooms.split(),family=families.split()),
                fully_disjoint=fully,same_plan=plan,missing=missing.split(),
                observed_rate=rate,planned_band=bounds.split())

splits={
 "row":expected("A1 B1 C1 D1","A2 B2 C2 D2","A B C D","N S","",False,False,"","1/2","1/2 1/2"),
 "station":expected("A1 A2 B1 B2 C1 C2","D1 D2","","S","K",False,False,"","0","0 0"),
 "room":expected("A1 A2 B1 B2","C1 C2 D1 D2","","","",True,True,"","1/4","1/4 1/4"),
 "missing":expected("A1 A2 B1 B2","C1 C2 D1 D2","","","",True,True,"C2","0","0 1/4"),
 "moved":expected("A1 A2 B1 B2 C2","C1 D1 D2","C","S","",False,False,"","0","0 0"),
}
old={"test":"C1 C2 D1 D2".split(),"version":7}
new={"test":"A1 A2 B1 B2".split(),"version":8}
updates={
 "positive":dict(before=old,requested=new["test"],valid=True,accepted=True,after=new),
 "negative":dict(before=old,requested=new["test"],valid=True,accepted=False,after=old),
}
actual=json.loads(Path(sys.argv[1]).read_bytes())
if actual!=dict(split=splits,transition=updates):
    raise SystemExit("independent disjointness/bounds/transition mismatch")
print("five group splits and two legal-input controls, versions and exact bounds verified")
