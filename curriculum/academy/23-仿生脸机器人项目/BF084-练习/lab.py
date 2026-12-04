"""Paper editor preview protocol. No ROS, GUI, transport or device."""
from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path

DOMAINS=('face','neck')
OPS=[
 ('start',1,None,None,0),('send',1,'face','face',1),('send',1,'neck','neck',2),
 ('send',1,'neck','face',3),('stop',1,None,None,4),('send',1,'face','face',5),
 ('ack',1,'face','face',6),('start',2,None,None,7),('ack',0,'neck','neck',8),
 ('ack',1,'neck','neck',9),('start',2,None,None,10),('send',1,'neck','neck',11),
 ('send',2,'face','face',12),('stop',1,None,None,13),('stop',2,None,None,14),
 ('ack',2,'neck','neck',15),('ack',2,'neck','neck',16),('send',2,'face','face',17),
 ('ack',2,'face','face',18)
]
BUSY=[
 ('external',9,'neck','neck',0),('start',1,None,None,1),('send',1,'face','face',2),
 ('send',1,'neck','neck',3),('stop',1,None,None,4),('ack',1,'face','face',5),
 ('ack',1,'neck','neck',6),('external',8,'face','face',7),
]

def replay(events):
    locks=dict.fromkeys(DOMAINS)
    pending=set()
    active=None
    last=0
    out=[]
    for op,epoch,domain,route,i in events:
        if op=='external':
            if locks[domain] is None:
                locks[domain]=['other',epoch]; status='external_claimed'
            else: status='busy'
        elif op=='start':
            if active is not None or pending: status='cannot_restart'
            elif epoch<=last: status='old_generation'
            else:
                active=last=epoch
                for d in DOMAINS:
                    if locks[d] is None: locks[d]=['preview',epoch]
                status='active'
        elif op=='send':
            if domain!=route:status='wrong_domain'
            elif epoch!=active:status='not_active_generation'
            elif locks[domain]!=['preview',epoch]:status='no_ownership'
            else:status='preview_reference'
        elif op=='stop':
            if epoch!=active:status='not_active_generation'
            else:
                active=None
                pending={d for d in DOMAINS if locks[d]==['preview',epoch]}
                status='release_requested'
        elif op=='ack':
            if domain!=route:status='wrong_domain'
            elif domain not in pending or locks[domain]!=['preview',epoch]:status='not_pending_owner'
            else:
                pending.remove(domain); locks[domain]=None
                status='released'
        out.append(dict(case=i,status=status,active=active,pending=sorted(pending),owners=deepcopy(locks),
                        reference_route=route if status=='preview_reference' else None))
    return out

def main():
    p=ArgumentParser();p.add_argument('--new-dir',type=Path);d=p.parse_args().new_dir
    s=json.dumps(dict(lesson='BF084',synthetic=True,ros_executed=False,contract='distinct_domain_release_receipts',
                      events={'normal':OPS,'contended':BUSY},trace={'normal':replay(OPS),'contended':replay(BUSY)}),
                 indent=2,sort_keys=True)+'\n'
    if d:
        d.mkdir();(d/'report.json').write_text(s,encoding='utf-8')
    else: print(s,end='')
if __name__=='__main__':main()
