import json
import sys
from pathlib import Path
report=json.loads(Path(sys.argv[1]).read_bytes())
want={
 "甲":(None,"matched","3/4","",".....","D1","P1",8,"11011011","3/4"),
 "乙":("data","different","3/4","","X....","D2","P1",8,"11011011","3/4"),
 "丙":("preprocess","different","1/2","甲乙",".X.XX","D1","P2",8,"00011011","1/2"),
 "丁":("budget","different","2/3","","..XXX","D1","P1",6,"110110","2/3"),
 "戊":("labels","different","3/4","乙丙","...X.","D1","P1",8,"10111011","3/4"),
 "己":("aggregate","different","3/4","","....X","D1","P1",8,"11011011","3/5"),
 "庚":("preprocess","unwitnessed","3/4","乙丙",".?.X.","D1",None,8,"10111011","3/4"),
 "辛":("aggregate","unwitnessed","3/4","","....?","D1","P1",8,"11011011",None),
}
keys="data preprocess budget labels aggregate".split()
names={".":"matched","X":"different","?":"unwitnessed"}
if set(report)!=set(want):
    raise SystemExit("eight report identities required")
for key,(first,state,calc,changed,marks,data,pre,budget,labels,aggregate) in want.items():
    expected=dict(input=dict(data=data,preprocess=pre,budget=budget,labels=list(map(int,labels)),aggregate=aggregate),
                  first_layer=first,state=state,recomputed=calc,overlap_changed=list(changed),
                  checks={k:names[m] for k,m in zip(keys,marks)})
    if report[key]!=expected:
        raise SystemExit("independent evidence table mismatch: "+key)
print("eight hand-derived evidence chains; five ordered checks and exact diagnostic ratios")
