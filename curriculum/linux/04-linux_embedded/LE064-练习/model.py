"""Synthetic ordered evidence only. No filesystem operations beyond loading fixture."""
import json
from pathlib import Path
FIXTURE=Path(__file__).with_name("cases.json")
STAGES=("prepare","write_complete","file_sync","rename","directory_sync")

def assess(card,steps,complete=False):
    display=dict(status="reject",visible=None,persistent_new=None,real_power_loss="not_tested")
    if tuple(s[0] for s in steps)!=STAGES[:len(steps)]:
        return display|dict(reason="order")
    for stage,who,era,passed in steps:
        expected=card["object"] if stage in STAGES[:3] else card["directory"]
        if (who,era)!=(expected,card["era"]):
            return display|dict(reason="identity")
        if passed is False:
            return display|dict(reason="explicit_error")
    if len(steps)<len(STAGES) and complete:
        return display|dict(reason="claimed_complete")
    renamed=steps[3][3] if len(steps)>=4 else False
    visible="new" if renamed is True else "old" if renamed is False else None
    enough=len(steps)==len(STAGES) and all(s[3] is True for s in steps)
    return display|dict(status="pass" if enough else "unknown",reason="sufficient" if enough else "incomplete",
                        visible=visible,persistent_new=True if enough else None)

def report():
    c=json.loads(FIXTURE.read_text())
    s=c["steps"]
    def change(i,j,value):
        edited=[list(x) for x in s]
        edited[i][j]=value
        return edited
    return dict(full=assess(c,s,True),prefixes=[assess(c,s[:n]) for n in range(5)],
                wrong_file=assess(c,change(2,1,"old"),True),
                wrong_directory=assess(c,change(4,1,"other"),True),
                stale=assess(c,change(4,2,"e1"),True),
                explicit=assess(c,change(4,3,False),True),
                missing=assess(c,change(4,3,None),True),
                premature=assess(c,s[:2]+[s[4],s[3],s[2]],True),
                incomplete=assess(c,s[:4],True))

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True))
