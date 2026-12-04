"""Path walk over fixed ordinary dictionaries, never operating on an OS path."""
import json
from collections import deque
from pathlib import Path

def tokens(path):
    # A trailing separator imposes a final-directory condition.
    return [x for x in path.split("/") if x] + (["."] if path.endswith("/") else [])

def walk(tree, start, path, *, follow_final=True, limit=6):
    if (not isinstance(path,str) or "\x00" in path or type(follow_final) is not bool
            or type(limit) is not int or limit < 0):
        raise ValueError("contract")
    trail=[]
    cur="r" if path.startswith("/") else start
    followed=0

    def finish(label):
        node=cur if label=="ok" else None
        return {"status":label,"node":node,"kind":tree[node]["kind"] if node else None,
                "followed":followed,"trail":trail}

    if not path:
        return finish("empty")
    if cur not in tree or tree[cur]["kind"]!="dir":
        return finish("bad_start")
    q=deque(tokens(path))
    while q:
        component=q.popleft()
        folder=tree[cur]
        if folder["kind"]!="dir":
            return finish("not_directory")
        if not folder["search"]:
            return finish("search_denied")
        if component==".":
            lead=cur
        elif component=="..":
            lead=folder["parent"]
        else:
            lead=folder["entries"].get(component)
        trail.append([cur,component,lead])
        if lead is None:
            return finish("missing_component")
        node=tree[lead]
        if node["kind"]=="symlink" and (q or follow_final):
            if followed==limit:
                return finish("link_budget")
            followed+=1
            target=node["target"]
            if target.startswith("/"):
                cur="r"
            q.extendleft(reversed(tokens(target)))
        else:
            cur=lead
    return finish("ok")

def load_fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def report():
    doc=load_fixture()
    return {k:walk(doc["tree"],cwd,path,follow_final=follow,limit=budget)
            for k,(cwd,path,follow,budget) in doc["cases"].items()}

if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
