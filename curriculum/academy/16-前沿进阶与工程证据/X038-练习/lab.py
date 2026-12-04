import argparse
import json
from pathlib import Path

TAPE=(1,4,2,5,3,0)
ITEMS={"甲":10,"乙":20,"丙":30}
CODES={k:i for i,k in enumerate(ITEMS)}
BASE=tuple((k,i) for i in range(2) for k in ITEMS)
SHUFFLED=tuple((k,i) for i in range(2) for k in ("丙","甲","乙"))

def perform(visits, identity, diagnostic=False):
    if len(visits)!=len(BASE) or set(visits)!=set(BASE):
        raise ValueError("duplicate or missing visit")
    cursor=0
    aux=0
    chosen={}
    for label,visit in visits:
        if identity:
            d=TAPE[CODES[label]+3*visit]
        else:
            d=TAPE[cursor%len(TAPE)]
            cursor+=1
        chosen[label+str(visit)]={"d":d,"value":ITEMS[label]+d-2}
        if diagnostic and (label,visit)==("乙",0):
            aux+=1
            if not identity:
                cursor+=1
    return dict(values=chosen,total=sum(x["value"] for x in chosen.values()),
                diagnostic=aux,public_reads=cursor,
                order=[k+str(i) for k,i in visits])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    p.add_argument("--duplicate-for-test",action="store_true")
    args=p.parse_args()
    visits=BASE[:-1]+(BASE[0],) if args.duplicate_for_test else BASE
    cases={"base":(visits,False),"shuffle":(SHUFFLED,False),"aux":(BASE,True)}
    report={}
    for name,(order,aux) in cases.items():
        report[name]={"public":perform(order,False,aux),"identity":perform(order,True,aux)}
    args.new_dir.mkdir()
    (args.new_dir/"report.json").write_text(json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+"\n",
                                           encoding="utf-8")

if __name__=="__main__":
    main()
