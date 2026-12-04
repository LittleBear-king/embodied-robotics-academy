"""Independent table of owner transitions and routing rights."""
import json,sys
from pathlib import Path
# status, active epoch, face owner, neck owner, pending letters, reference domain
P=('preview',1);Q=('preview',2);E=('other',9);F=('other',8)
NORMAL=[
 ('active',1,P,P,'',None),('preview_reference',1,P,P,'','face'),
 ('preview_reference',1,P,P,'','neck'),('wrong_domain',1,P,P,'',None),
 ('release_requested',None,P,P,'fn',None),('not_active_generation',None,P,P,'fn',None),
 ('released',None,None,P,'n',None),('cannot_restart',None,None,P,'n',None),
 ('not_pending_owner',None,None,P,'n',None),('released',None,None,None,'',None),
 ('active',2,Q,Q,'',None),('not_active_generation',2,Q,Q,'',None),
 ('preview_reference',2,Q,Q,'','face'),('not_active_generation',2,Q,Q,'',None),
 ('release_requested',None,Q,Q,'fn',None),('released',None,Q,None,'f',None),
 ('not_pending_owner',None,Q,None,'f',None),('not_active_generation',None,Q,None,'f',None),
 ('released',None,None,None,'',None)]
BUSY=[('external_claimed',None,None,E,'',None),('active',1,P,E,'',None),
      ('preview_reference',1,P,E,'','face'),('no_ownership',1,P,E,'',None),
      ('release_requested',None,P,E,'f',None),('released',None,None,E,'',None),
      ('not_pending_owner',None,None,E,'',None),('external_claimed',None,F,E,'',None)]
def need(ok,msg):
    if not ok:raise SystemExit(msg)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    need((d['lesson'],d['synthetic'],d['ros_executed'],d['contract'])==
        ('BF084',True,False,'distinct_domain_release_receipts'),'scope')
    need(set(d['trace'])==set(d['events'])=={'normal','contended'},'scenarios')
    code={'f':'face','n':'neck'}
    for name,tab in [('normal',NORMAL),('contended',BUSY)]:
        tr=d['trace'][name]; ev=d['events'][name]
        need(len(tr)==len(ev)==len(tab),name+' coverage')
        for i,((s,g,f,n,p,r),e,x) in enumerate(zip(tab,ev,tr)):
            need(x==dict(case=i,status=s,active=g,pending=[code[c] for c in p],
                        owners=dict(face=None if f is None else list(f),neck=None if n is None else list(n)),
                        reference_route=r),name+str(i)+' state')
            need(e[4]==i,name+' event order')
            if r:
                need(e==['send',g,r,r,i] and x['owners'][r]==['preview',g],name+' routing')
    for i,ev in {3:['send',1,'neck','face',3],5:['send',1,'face','face',5],
        7:['start',2,None,None,7],8:['ack',0,'neck','neck',8],
        9:['ack',1,'neck','neck',9],11:['send',1,'neck','neck',11],
        13:['stop',1,None,None,13],16:['ack',2,'neck','neck',16]}.items():
        need(d['events']['normal'][i]==ev,'negative cause '+str(i))
    print('BF084: 27 events, two separate domains, pending/released and external owner verified')
if __name__=='__main__':main()
