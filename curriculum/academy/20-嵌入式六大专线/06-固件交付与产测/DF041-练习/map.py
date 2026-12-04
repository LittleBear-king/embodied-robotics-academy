from itertools import product

BOARD={'P':('FRAME',(2,3)), 'Q':('MARK',(5,7))}
def audit(rows, flip):
    if len(rows)!=2 or set(row[0] for row in rows)!=set(BOARD):
        return 'IDENTITY'
    if any(net!=BOARD[t][0] for t,net,_,_ in rows):
        return 'NET'
    for target,_,observed,_ in rows:
        x,y=BOARD[target][1]
        expected=(20+(-x if flip else x),10+y)
        if expected!=observed:
            return 'GEOMETRY'
    matched={target:order for target,_,_,order in rows}
    return 'PAPER_READY' if matched['P']<matched['Q'] else 'ORDER'

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    p=('P','FRAME',(18,13),1)
    q=('Q','MARK',(15,17),2)
    cases=(
        ((p,q),True,'PAPER_READY'),
        ((q,p),True,'PAPER_READY'),
        ((p,p),True,'IDENTITY'),
        ((p,('Q','FRAME',q[2],2)),True,'NET'),
        ((p,q),False,'GEOMETRY'),
        ((p,(*q[:3],1)),True,'ORDER'),
        ((p,(*q[:3],0)),True,'ORDER'),
    )
    for rows, flip, want in cases:
        check(audit(rows,flip),want)
    count=0
    coords=((18,13,15,17),(22,13,25,17))
    for mirror, submitted, net_ok, typo, a,b in product(range(2),range(2),range(2),range(2),range(3),range(3)):
        px,py,qx,qy=coords[submitted]
        rows=(('P','FRAME',(px+typo,py),a),('Q',('FRAME','MARK')[net_ok],(qx,qy),b))
        failed=(not net_ok, mirror+submitted!=1 or typo==1,a>=b,True)
        want=('NET','GEOMETRY','ORDER','PAPER_READY')[failed.index(True)]
        check(audit(rows,bool(mirror)),want)
        count+=1
    print(f'PASS fixed={len(cases)} independent={count} synthetic_only')

if __name__=='__main__':
    main()
