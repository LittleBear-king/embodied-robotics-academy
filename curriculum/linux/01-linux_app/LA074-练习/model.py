import json
from pathlib import Path

def account(arena,page,block,request,probe,live):
    if (not all(type(x)is int and x>0 for x in (arena,page,block,request,probe))
            or arena%page or page%block or request>block or probe%block
            or not all(type(k)is int and 0<=k<arena//block for k in live)
            or len(set(live))!=len(live)):
        raise ValueError("contract")
    occupied=sorted(live)
    ends=[-1,*occupied,arena//block]
    biggest=max((b-a-1)*block for a,b in zip(ends,ends[1:]))
    pages=len({k*block//page for k in occupied})
    return {"payload":len(live)*request,"occupied":len(live)*block,
            "internal":len(live)*(block-request),"free":arena-len(live)*block,
            "largest":biggest,"fits":biggest>=probe,
            "retain":arena,"eligible":arena-pages*page,"after_model_release":pages*page}

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    for mode,live in f.pop("modes").items():
        print(mode,account(**f,live=live))
