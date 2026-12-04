from itertools import product

def compare(rows):
    paired={}
    for point, way, context, residual in rows:
        if context!='FROZEN':
            continue
        if point not in (1,2) or way not in ('UP','DOWN') or type(residual) is not int:
            return 'INVALID',()
        index=point,way
        if index in paired and paired[index]!=residual:
            return 'CONFLICT',()
        paired[index]=residual
    if len(paired)!=4:
        return 'UNPROVEN',()
    gaps=tuple(paired[t,'UP']-paired[t,'DOWN'] for t in (1,2))
    return ('PAPER_SPLIT' if max(map(abs,gaps))>2 else 'PAPER_WITHIN',gaps)

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    a,b,c,d=((1,'UP','FROZEN',1),(1,'DOWN','FROZEN',-1),
             (2,'UP','FROZEN',-2),(2,'DOWN','FROZEN',2))
    fixed=(
        ((a,b,c,d),('PAPER_SPLIT',(2,-4))),
        ((d,c,b,a),('PAPER_SPLIT',(2,-4))),
        ((a,b),('UNPROVEN',())),
        ((a,b,c,(2,'DOWN','OTHER',2)),('UNPROVEN',())),
        ((a,b,c,(2,'DOWN','FROZEN',0)),('PAPER_WITHIN',(2,-2))),
        ((a,b,c,d,a),('PAPER_SPLIT',(2,-4))),
        ((a,b,c,d,(1,'UP','FROZEN',0)),('CONFLICT',())),
        ((a,b,c,(2,'UNKNOWN','FROZEN',0)),('INVALID',())),
    )
    for rows,want in fixed:
        check(compare(rows),want)
    n=0
    table=((0,-1,-2,-3,-4),(1,0,-1,-2,-3),(2,1,0,-1,-2),(3,2,1,0,-1),(4,3,2,1,0))
    for a,b,c,d in product(range(-2,3),repeat=4):
        gaps=(table[a+2][b+2],table[c+2][d+2])
        permitted={-2,-1,0,1,2}
        predicted=('PAPER_WITHIN' if set(gaps)<=permitted else 'PAPER_SPLIT',gaps)
        check(compare(((1,'UP','FROZEN',a),(1,'DOWN','FROZEN',b),(2,'UP','FROZEN',c),(2,'DOWN','FROZEN',d))),predicted)
        n+=1
    print(f'PASS fixed={len(fixed)} independent={n} synthetic_only')
if __name__=='__main__':
    main()
