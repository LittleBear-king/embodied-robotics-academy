from itertools import product

def review(events):
    positive, negative = set(), set()
    ignored = 0
    for tick,generation,challenge,kind,root,result in events:
        if (generation,challenge)!=(2,'Q7') or not 3<=tick<8 or root!='external' or kind not in ('OUTPUT','RESPONSE') or result not in ('PASS','FAIL'):
            ignored += 1
        else:
            (positive if result=='PASS' else negative).add(kind)
    missing = {'OUTPUT','RESPONSE'}-(positive|negative)
    overlap = positive&negative
    return ('CONFLICT' if overlap else 'FAIL' if negative else 'UNPROVEN' if missing else 'PAPER_ELIGIBLE',
            tuple(sorted(missing)),tuple(sorted(negative)),tuple(sorted(overlap)),ignored)

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    out = (3,2,'Q7','OUTPUT','external','PASS')
    response = (7,2,'Q7','RESPONSE','external','PASS')
    fail = (5,2,'Q7','RESPONSE','external','FAIL')
    fixed = (
        ((out,response), ('PAPER_ELIGIBLE',(),(),(),0)),
        ((out,fail), ('FAIL',(),('RESPONSE',),(),0)),
        ((out,response,fail), ('CONFLICT',(),('RESPONSE',),('RESPONSE',),0)),
        ((out,(7,2,'Q7','RESPONSE','app','PASS')), ('UNPROVEN',('RESPONSE',),(),(),1)),
        ((out,(7,2,'Q7','RESPONSE','relay_of_app','PASS')), ('UNPROVEN',('RESPONSE',),(),(),1)),
        ((out,(8,*response[1:])), ('UNPROVEN',('RESPONSE',),(),(),1)),
        ((out,(7,1,*response[2:])), ('UNPROVEN',('RESPONSE',),(),(),1)),
        ((out,(7,2,'Q6',*response[3:])), ('UNPROVEN',('RESPONSE',),(),(),1)),
        ((out,out), ('UNPROVEN',('RESPONSE',),(),(),0)),
        ((fail,), ('FAIL',('OUTPUT',),('RESPONSE',),(),0)),
    )
    for case,want in fixed:
        check(review(case),want)
    count = 0
    for a,b in product(product((2,3,7,8),(1,2),('Q6','Q7'),('external','app'),('PASS','FAIL')),repeat=2):
        score = []
        for t,g,q,origin,value in (a,b):
            eligible = (t in (3,7)) * (g==2) * (q=='Q7') * (origin=='external')
            score.append(eligible*(1+(value=='FAIL')))
        names = ('OUTPUT','RESPONSE')
        missing = tuple(k for k,s in zip(names,score) if s==0)
        bad = tuple(k for k,s in zip(names,score) if s==2)
        want = ('FAIL' if bad else 'UNPROVEN' if missing else 'PAPER_ELIGIBLE',missing,bad,(),len(missing))
        events = [(x[0],x[1],x[2],kind,*x[3:]) for kind,x in zip(names,(a,b))]
        check(review(events),want)
        count += 1
    print(f'PASS fixed={len(fixed)} independent={count} synthetic_only')

if __name__=='__main__':
    main()
