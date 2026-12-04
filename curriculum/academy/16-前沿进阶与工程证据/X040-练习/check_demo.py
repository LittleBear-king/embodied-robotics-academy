import json
from pathlib import Path
import sys

actual=json.loads(Path(sys.argv[1]).read_bytes())
table={
 "A":(".....",None,True,"5/8",[],[],["5/8","5/8"]),
 "B":(".....",None,True,"5/8",[],[],["5/8","5/8"]),
 "C":("x....","assets",False,"5/8",[],[],["5/8","5/8"]),
 "D":(".?...", "pipeline",False,"5/8",[],[],["5/8","5/8"]),
 "E":("...x.","rows",False,"5/8",[],["P2","P3"],["5/8","5/8"]),
 "F":("....x","metric",False,"2/3",[],[],["5/8","5/8"]),
 "G":("...??","rows",False,None,["H2"],[],["5/8","7/8"]),
 "H":("..x?x","stop",False,"7/8",["H2"],[],["5/8","7/8"]),
}
fields="assets pipeline stop rows metric".split()
mark={".":"match","?":"unknown","x":"different"}
if set(actual)!=set(table):
    raise SystemExit("eight independent case IDs required")
for key,(marks,first,accepted,claimed,missing,changed,band) in table.items():
    want=dict(checks={k:mark[m] for k,m in zip(fields,marks)},first=first,
              accepted=accepted,claimed=claimed,unknown_rows=missing,
              changed_rows=changed,plan_band=band)
    if actual[key]!=want:
        raise SystemExit("independent baseline contract mismatch: "+key)
print("eight dossiers, exact weighted ranges, first barriers, representation control")
