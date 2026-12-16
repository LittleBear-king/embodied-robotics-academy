from itertools import product

EVENTS=("cancel","ack","finish","review","noop")
FIXTURES={
    "plain":("finish","review"),
    "cancel_late":("finish","review","cancel","ack"),
    "cancel_early":("cancel","finish","review","ack"),
    "finished_not_reviewed":("finish","cancel","review"),
    "early_ack":("ack","cancel","finish","review"),
    "review_retry":("review","finish","review","review"),
    "duplicate_cancel":("cancel","cancel","ack","ack","review"),
}
EXPECTED={
    "plain":(False,False,True,1),
    "cancel_late":(True,True,True,1),
    "cancel_early":(True,True,True,None),
    "finished_not_reviewed":(True,False,True,None),
    "early_ack":(True,False,True,None),
    "review_retry":(False,False,True,2),
    "duplicate_cancel":(True,True,False,None),
}


def need(test,label):
    if not test:
        raise ValueError(label)


def review(rows, key=("card","II")):
    cancelled=ack=finished=False
    kept=None
    for i,(identity,event) in enumerate(rows):
        need(event in EVENTS,"unknown event")
        if identity!=key:
            continue
        if event=="cancel":
            cancelled=True
        elif event=="ack" and cancelled:
            ack=True
        elif event=="finish":
            finished=True
        elif event=="review" and finished and not cancelled and kept is None:
            kept=i
    return cancelled,ack,finished,kept


def straight(events):
    c=next((i for i,e in enumerate(events) if e=="cancel"),len(events))
    f=next((i for i,e in enumerate(events) if e=="finish"),len(events))
    ack=any(e=="ack" and i>c for i,e in enumerate(events))
    kept=next((i for i,e in enumerate(events) if e=="review" and f<i<c),None)
    return c<len(events),ack,f<len(events),kept


def keyed(events):
    return [(("card","II"),e) for e in events]


def main():
    for name, steps in FIXTURES.items():
        result=review(keyed(steps))
        need(result==EXPECTED[name]==straight(steps),"hand row")
        print(name,*result)
    for events in product(EVENTS, repeat=4):
        need(review(keyed(events))==straight(events),"event predicate")
    bad=[(("card","I"),"cancel")]+keyed(("finish","review"))
    need(review(bad)==(False,False,True,2),"old token")
    try:
        review(keyed(("bogus",)))
    except ValueError as exc:
        need(str(exc)=="unknown event","wrong reason")
    else:
        raise ValueError("invalid tag accepted")
    need(review(keyed(("finish","review","cancel")))[3]==1,"no retroactive erase")
    print("625 traces; 7 hand rows; 3 controls")


if __name__=="__main__":
    main()
