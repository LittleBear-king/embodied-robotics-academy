"""Paper request ledger only. No command, devices, network, clock or storage I/O."""
from itertools import product
import sys


def stream(events):
    generation = 1
    entries = {}
    outputs = []
    for op,gen,seq,fingerprint in events:
        if op=="advance":
            if gen <= generation:
                outputs.append("bad-generation")
            else:
                generation = gen
                entries = {}
                outputs.append("new-generation")
            continue
        if gen != generation:
            outputs.append("foreign-generation")
            continue
        record = entries.get(seq)
        if op=="submit":
            if record is None:
                entries[seq] = (fingerprint,False)
                outputs.append("new-work")
            elif record[0] != fingerprint:
                outputs.append("content-conflict")
            else:
                outputs.append("replay-result" if record[1] else "in-progress")
        elif record is None or record[0]!=fingerprint:
            outputs.append("no-bound-attempt")
        elif record[1]:
            outputs.append("duplicate-completion")
        else:
            entries[seq] = (fingerprint,True)
            outputs.append("commit-once")
    return outputs


def at_end(head):
    op,gen,seq,payload=head[-1]
    prior=head[:-1]
    latest= max([1]+[g for k,g,_,_ in prior if k=="advance"])
    if op=="advance":
        return "new-generation" if gen>latest else "bad-generation"
    if gen!=latest:
        return "foreign-generation"
    boundary=next((i for i,(k,g,_,_) in enumerate(prior)
                   if k=="advance" and g==latest and latest>1),-1)
    first=next((i for i in range(boundary+1,len(prior))
                if prior[i][:3]==("submit",gen,seq)),None)
    if first is None:
        return "new-work" if op=="submit" else "no-bound-attempt"
    bound=prior[first][3]
    if payload!=bound:
        return "content-conflict" if op=="submit" else "no-bound-attempt"
    complete=("complete",gen,seq,bound) in prior[first+1:]
    if op=="submit":
        return "replay-result" if complete else "in-progress"
    return "duplicate-completion" if complete else "commit-once"


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


def main():
    sa=("submit",1,7,"甲")
    sb=("submit",1,7,"乙")
    ca=("complete",1,7,"甲")
    cb=("complete",1,7,"乙")
    ag=("advance",2,0,"")
    sn=("submit",2,7,"甲")
    cn=("complete",2,7,"甲")
    cases=[
        ([sa,sa,ca,sa,ca],["new-work","in-progress","commit-once","replay-result","duplicate-completion"]),
        ([sa,sb,cb,ca],["new-work","content-conflict","no-bound-attempt","commit-once"]),
        ([ca,sa,ca,ag,sa,sn,ca,cn],["no-bound-attempt","new-work","commit-once","new-generation","foreign-generation","new-work","foreign-generation","commit-once"]),
    ]
    for h,w in cases:
        check(stream(h),w)
        check([at_end(h[:i+1]) for i in range(len(h))],w)
    deck=(sa,sb,ca,cb,ag,sn,cn,("advance",1,0,""),("submit",1,8,"甲"))
    n=0
    for h in product(deck,repeat=4):
        check(stream(h),[at_end(h[:i+1]) for i in range(len(h))])
        n+=1
    print(f"3 anchored sequences; {n} histories, {n*4} prefix decisions")
    if "report" in sys.argv:
        for h,_ in cases:
            print(*stream(h))


if __name__=="__main__":
    main()
