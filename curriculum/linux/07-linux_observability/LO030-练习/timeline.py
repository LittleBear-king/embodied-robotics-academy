"""Synthetic staged accounting: no live calls, probes, or external data."""
from itertools import permutations
import json
from sys import argv

def analyze(rows, receipts):
    slots={}
    repeats=rejected=0
    for seq,scope,key,edge,tick,value in rows:
        if (scope!="paper-source@4" or type(seq) is not int or not 1<=seq<=11 or
                type(tick) is not int or type(value) is not int or not key or edge not in ("in","out")):
            rejected+=1
            continue
        seen=slots.setdefault(seq,set())
        value_tuple=(key,edge,tick,value)
        if value_tuple in seen:
            repeats+=1
        seen.add(value_tuple)
    gaps=sorted(set(range(1,12))-slots.keys())
    clashes=sorted(k for k,v in slots.items() if len(v)>1)
    grouped={}
    for seq,rs in sorted(slots.items()):
        if len(rs)==1:
            key,edge,tick,value=next(iter(rs))
            grouped.setdefault(key,[]).append((seq,edge,tick,value))
    answers={}
    for key,rs in sorted(grouped.items()):
        starts=[x for x in rs if x[1]=="in"]
        ends=[x for x in rs if x[1]=="out"]
        if len(starts)>1 or len(ends)>1:
            answers[key]=["unknown","many_edges"]
        elif not starts or not ends:
            answers[key]=["unknown","missing_in" if not starts else "missing_out"]
        else:
            start,end=starts[0],ends[0]
            if start[0]>=end[0] or start[2]>end[2]:
                answers[key]=["unknown","order"]
            elif any(start[0]<ix<end[0] for ix in gaps+clashes):
                answers[key]=["unknown","broken_coverage"]
            else:
                output=end[3]
                status="paper-error" if output<0 else "paper-short" if output<start[3] else "paper-full"
                answers[key]=["paired",end[2]-start[2],status,
                              "confirmed" if (key,output) in receipts else "not_established"]
    return {"pairs":answers,"gaps":gaps,"clashes":clashes,"replays":repeats,"rejected":rejected}

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    p="paper-source@4"
    rows=[(1,p,"visual@4:1","in",2,8),(2,p,"visual@4:1","out",5,3),
          (3,p,"control@3:1","in",6,8),(4,p,"control@3:1","out",7,-2),
          (5,p,"visual@4:2","in",8,4),(7,p,"visual@4:2","out",12,4),
          (8,p,"log@2:1","in",13,4),(9,p,"log@3:1","out",14,4),
          (10,p,"control@3:2","in",15,4),(11,p,"control@3:2","out",18,4)]
    receipts={("control@3:2",4),("visual@5:1",3)}
    mixed=rows+[rows[0],(6,"paper-source@5","visual@4:2","out",10,4)]
    data=analyze(mixed,receipts)
    expected={"control@3:1":["paired",1,"paper-error","not_established"],
              "control@3:2":["paired",3,"paper-full","confirmed"],
              "log@2:1":["unknown","missing_out"],"log@3:1":["unknown","missing_in"],
              "visual@4:1":["paired",3,"paper-short","not_established"],
              "visual@4:2":["unknown","broken_coverage"]}
    need(data["pairs"]==expected and data["gaps"]==[6] and data["replays"]==data["rejected"]==1,"manual")
    filled=analyze(mixed+[(6,p,"other@1:1","in",9,2)],receipts)
    need(filled["pairs"]["visual@4:2"]==["paired",4,"paper-full","not_established"],"fill")
    clash=analyze(mixed+[(2,p,"visual@4:1","out",5,7)],receipts)
    need(clash["clashes"]==[2] and clash["pairs"]["visual@4:1"]==["unknown","missing_out"],"collision")
    n=0
    for prefix in permutations(mixed[:6]):
        need(analyze(list(prefix)+mixed[6:],receipts)==data,"arrival ordering")
        n+=1
    return {"main":data,"valid_fill":filled,"slot_clash":clash,"permutations":n,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
