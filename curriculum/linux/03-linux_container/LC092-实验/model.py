"""Replay and print a graph of imaginary states, never control a system."""
import json
import re
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def table(edges):
    result={}
    for source, event, target in edges:
        if not all(type(x) is str and re.fullmatch("[a-z]+",x) for x in (source,event,target)):
            raise ValueError("invalid graph token")
        if (source,event) in result:
            raise ValueError("ambiguous edge")
        result[source,event]=target
    return result

def dot(edges):
    return "digraph paper {\n" + "".join(
        f'  {source} -> {target} [label="{event}"];\n'
        for (source,event),target in table(edges).items()) + "}"

def replay(doc, events):
    state=doc["initial"]
    transitions=table(doc["edges"])
    handled=[]
    for epoch,event,guard in events:
        if guard is not None and type(guard) is not bool:
            raise ValueError("invalid guard")
        before=state
        if epoch!=doc["epoch"]:
            decision="foreign"
        elif (state,event) not in transitions:
            decision="no_edge"
        elif guard is None:
            decision="guard_unproven"
        elif not guard:
            decision="guard_denied"
        else:
            state=transitions[state,event]
            decision="taken"
        handled.append((before,event,decision,state))
    return state,handled

if __name__=="__main__":
    d=load()
    print(dot(d["edges"]))
    for k in ("baseline","adversarial"):
        final, rows=replay(d,d[k])
        print(k,final)
        for row in rows:
            print(*row)
    print("real_controller_and_rollout=NOT_RUN")
