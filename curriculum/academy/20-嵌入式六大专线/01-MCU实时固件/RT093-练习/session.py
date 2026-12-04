from itertools import product

# accepted only into a paper ledger; no action semantic.
def route(card):
    src,version,session,t=card
    if src!='desk':
        return ('wrong-source',False)
    if version!='v2':
        return ('wrong-schema',False)
    if session!=4:
        return ('wrong-session',False)
    if t<8:
        return ('before-window',False)
    if t>=12:
        return ('expired',False)
    return ('paper-record',False)

def oracle(card):
    a,b,c,d=card
    score=(16*(a!='desk')+8*(b!='v2')+4*(c!=4)
           +2*(d in (7,))+1*(d in (12,13)))
    label={0:'paper-record',1:'expired',2:'before-window',3:'wrong-session',
           4:'wrong-schema',5:'wrong-source'}[score.bit_length()]
    return label,False

def check(card,want=None):
    a,b=route(card),oracle(card)
    if a!=b or a[1] is not False or (want is not None and a[0]!=want):
        raise RuntimeError((card,a,b,want))
    return a

def main():
    cases=[
        (('desk','v2',4,8),'paper-record'),
        (('desk','v2',4,11),'paper-record'),
        (('desk','v2',4,7),'before-window'),
        (('desk','v2',4,12),'expired'),
        (('desk','v2',3,9),'wrong-session'),
        (('other','v2',4,9),'wrong-source'),
        (('desk','v1',4,9),'wrong-schema'),
        (('other','v1',3,13),'wrong-source'),
        (('desk','v1',3,13),'wrong-schema'),
        (('desk','v2',3,13),'wrong-session'),
    ]
    for i,(c,want) in enumerate(cases,1):
        print(i,*check(c,want))
    count=0
    for c in product(('desk','other','unknown'),('v1','v2'),(3,4,5),range(7,14)):
        check(c)
        count+=1
    print('grid',count,'classification only; action always false')
if __name__=='__main__':
    main()
