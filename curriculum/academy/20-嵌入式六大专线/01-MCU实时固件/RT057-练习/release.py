"""Paper ownership tokens. No resource, API, device, or callback is operated."""
from itertools import product
import sys

EVENT_SOURCES={"complete":"observer","detach":"owner"}


def explain(rows):
    latest=0
    active=False
    evidence=set()
    returns=[]
    badges=[]
    for event,gen,source in rows:
        if event=="grant":
            if source!="ledger" or active or gen<=latest:
                badges.append("grant-denied")
            else:
                latest,active,evidence=gen,True,set()
                badges.append("granted")
            continue
        if EVENT_SOURCES[event]!=source:
            badges.append("wrong-source")
        elif gen!=latest or latest==0:
            badges.append("foreign-generation")
        elif not active or event in evidence:
            badges.append("duplicate")
        else:
            evidence.add(event)
            if len(evidence)==2:
                active=False
                returns.append(gen)
                badges.append("return-once")
            else:
                badges.append("evidence-only")
    return badges,returns


def oracle(head,previous):
    event,gen,source=head[-1]
    prior=head[:-1]
    good_grants=[(i,x[1]) for i,x in enumerate(prior)
                 if previous[i]=="granted"]
    latest_i,latest=(good_grants[-1] if good_grants else (-1,0))
    old_badges=previous[latest_i+1:]
    active=latest!=0 and "return-once" not in old_badges
    if event=="grant":
        return "granted" if source=="ledger" and not active and gen>latest else "grant-denied"
    if source!=EVENT_SOURCES[event]:
        return "wrong-source"
    if gen!=latest or not latest:
        return "foreign-generation"
    seen={row[0] for row,badge in zip(prior[latest_i+1:],old_badges)
          if badge=="evidence-only"}
    if not active or event in seen:
        return "duplicate"
    return "return-once" if seen else "evidence-only"


def baseline(rows):
    badges=[]
    for i in range(len(rows)):
        badges.append(oracle(rows[:i+1],badges))
    return badges,[r[1] for r,b in zip(rows,badges) if b=="return-once"]


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    g=("grant",1,"ledger")
    c=("complete",1,"observer")
    d=("detach",1,"owner")
    g2=("grant",2,"ledger")
    c2=("complete",2,"observer")
    d2=("detach",2,"owner")
    wrong=("detach",1,"observer")
    anchors=[
        ([g,c,c,d,d],(["granted","evidence-only","duplicate","return-once","duplicate"],[1])),
        ([g,d,c,g2,c,d,c2,d2],(["granted","evidence-only","return-once","granted","foreign-generation","foreign-generation","evidence-only","return-once"],[1,2])),
        ([g,c,wrong,g2,d],(["granted","evidence-only","wrong-source","grant-denied","return-once"],[1])),
    ]
    for rows,want in anchors:
        check(explain(rows),want)
        check(baseline(rows),want)
    deck=(g,c,d,g2,c2,d2,wrong)
    n=0
    for rows in product(deck,repeat=5):
        result=explain(rows)
        check(result,baseline(rows))
        check(result[1],sorted(set(result[1])))
        n+=1
    print(f"3 fixed histories; {n} independent histories")
    if "report" in sys.argv:
        for _,want in anchors:
            print(*want)


if __name__=="__main__":
    main()
