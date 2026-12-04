import json
from pathlib import Path

VOLUME=["paper",8]


def verify(case):
    before, after = case["before"],case["after"]
    initial, current = before["task"],after["task"]
    replaced=initial!=current
    volume = before["bound"]==after["bound"]==VOLUME
    old, new=before["evidence"],after["evidence"]
    exact_write=[initial,VOLUME,"write","mark-8",True]
    exact_read=[current,VOLUME,"read","mark-8",True]
    sync=old==exact_write
    observed=new==exact_read
    identity=before["owner"]==after["owner"]==["archive",3]
    retained=before["protected"]==after["protected"]==[["backup",4],["shared",7]]
    network=after["path"]==[current,"panel","allowed"]
    no_stale_path=after["old_visible"] is False
    evidence=dict(replaced=replaced,volume=volume,write=sync,read=observed,
                  ownership=identity,retained=retained,path=network,old_unbound=no_stale_path)
    failed=[gate for gate,value in evidence.items() if not value]
    return dict(evidence=evidence,failed=failed,status="verified" if not failed else "not-verified",effects=0)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def examples():
    raw=load()
    for f in raw["cases"]:
        yield f,{side:{**values,**f.get(side,{})} for side,values in raw["base"].items()}


if __name__=="__main__":
    for f,c in examples():
        print(f["name"],json.dumps(verify(c)))
