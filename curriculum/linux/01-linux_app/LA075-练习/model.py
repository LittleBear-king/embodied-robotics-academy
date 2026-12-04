import json
from pathlib import Path

def evaluate(count,width,page,ceiling,virtual_used,resident_used,resident_limit,touch,virtual_limit):
    if (not all(type(x) is int and x>=0 for x in
                (count,width,page,ceiling,virtual_used,resident_used,resident_limit,virtual_limit))
            or min(count,width,page)<1 or virtual_used>virtual_limit or resident_used>resident_limit):
        raise ValueError("contract")
    if count>ceiling//width:
        return ("size-overflow",None,virtual_used,resident_used,0)
    payload=count*width
    slots=(payload+page-1)//page
    virtual=slots*page
    if any(type(i) is not int or not 0<=i<slots for i in touch):
        raise ValueError("touch index")
    if virtual>virtual_limit-virtual_used:
        return ("entry-rejected",virtual,virtual_used,resident_used,0)
    seen=set()
    for i in touch:
        if i in seen:
            continue
        if page>resident_limit-resident_used:
            return ("touch-blocked",virtual,virtual_used+virtual,resident_used,len(seen))
        seen.add(i)
        resident_used+=page
    return ("complete",virtual,virtual_used+virtual,resident_used,len(seen))

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    for mode,limit in f.pop("modes").items():
        print(mode,*evaluate(**f,virtual_limit=limit))
