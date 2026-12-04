import json
from pathlib import Path


def replay(f):
    value=content=visible=directory="old"
    pending=None
    history=[]
    out=None
    for kind,data in f["rows"]:
        note="recorded"
        if kind=="write":
            pending=data
        elif kind=="accept":
            if pending is None:
                raise ValueError("accept without write")
            value,pending=pending,None
        elif kind=="content":
            if data=="ok":
                content=value
            elif data=="error":
                note="barrier-error"
            else:
                raise ValueError("content result")
        elif kind=="publish":
            visible=value
        elif kind=="directory":
            if data=="ok":
                directory=visible
            elif data=="error":
                note="barrier-error"
            else:
                raise ValueError("directory result")
        elif kind=="cut":
            out = directory if directory==content else "unproved"
            note="paper-cut"
        else:
            raise ValueError("kind")
        history.append([kind,note,value,visible,content,directory])
        if kind=="cut":
            break
    claim="fresh" if out==f["wanted"] else "missing-cut" if out is None else "unproved" if out=="unproved" else "different"
    return dict(claim=claim,recovered=out,history=history)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__=="__main__":
    for f in load():
        print(f["name"],json.dumps(replay(f)))
