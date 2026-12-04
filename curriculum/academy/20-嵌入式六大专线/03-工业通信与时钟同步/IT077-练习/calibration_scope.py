from itertools import product

KEY = ("paper-axis", "module-A", 9, "bundle-4")
EXPECTED = {"zero": 30, "step": 4}
REF = {"origin": 0, "positive": 8}
START, END = 20, 26


def audit(rows, key=KEY, cut=26):
    wanted = {("active", k): v for k,v in EXPECTED.items()}
    wanted.update({("independent", k): v for k,v in REF.items()})
    fields = {}
    for label, value in wanted.items():
        role, name = label
        observed = {raw for ident, src, t, tag, raw in rows
                    if (ident, src, tag) == (key, role, name) and
                    START <= t <= min(END,cut)}
        fields[label] = ("MISSING" if not observed else
                         "CONFLICT" if len(observed)>1 else
                         "MATCH" if value in observed else "MISMATCH")
    outcomes = set(fields.values())
    overall = ("CONFLICT" if "CONFLICT" in outcomes else
               "INVALID" if "MISMATCH" in outcomes else
               "REQUALIFIED" if outcomes == {"MATCH"} else
               "PENDING" if cut<END else "UNPROVEN")
    return overall,fields


def main():
    old = (*KEY[:2],8,KEY[3])
    other = (KEY[0],"module-B",*KEY[2:])
    version = (*KEY[:3],"bundle-3")
    def row(role,name,value,key=KEY,t=22):
        return key,role,t,name,value
    base = [row("active","zero",30),row("active","step",4),
            row("independent","origin",0),row("independent","positive",8)]
    def change(i, key=KEY, t=22, role=None, value=None):
        _,old_role,_,name,raw=base[i]
        return base[:i]+[row(old_role if role is None else role,name,
                             raw if value is None else value,key,t)]+base[i+1:]
    cases = [
        (base,26,"REQUALIFIED"),
        (base[::-1],26,"REQUALIFIED"),
        (base+base,26,"REQUALIFIED"),
        (base[:2],26,"UNPROVEN"),
        (base[2:],26,"UNPROVEN"),
        (base[:2],25,"PENDING"),
        (change(0,value=31),26,"INVALID"),
        (change(1,value=5),26,"INVALID"),
        (change(2,value=1),26,"INVALID"),
        (change(3,value=-8),26,"INVALID"),
        (change(3,key=old),26,"UNPROVEN"),
        (change(3,key=other),26,"UNPROVEN"),
        (change(3,key=version),26,"UNPROVEN"),
        (change(3,role="echo"),26,"UNPROVEN"),
        (change(1,role="saved"),26,"UNPROVEN"),
        (change(1,t=19),26,"UNPROVEN"),
        (change(3,t=20),26,"REQUALIFIED"),
        (change(3,t=26),26,"REQUALIFIED"),
        (change(3,t=27),27,"UNPROVEN"),
        (change(3,t=26),24,"PENDING"),
        (base+[row("independent","positive",-8)],26,"CONFLICT"),
        (base+[row("independent","positive",-8,old)],26,"REQUALIFIED"),
        (base+[row("active","zero",99,t=27)],27,"REQUALIFIED"),
    ]
    for i,(rows,cut,want) in enumerate(cases,1):
        got,fields=audit(rows,cut=cut)
        if got!=want or len(fields)!=4:
            raise AssertionError((i,got,fields,want))
    if audit(change(3,key=old))[1][("independent","positive")]!="MISSING":
        raise AssertionError("invalid input must not masquerade as calibration drift")

    grid=0
    lower=[(k,r,t) for k,r,t in product((KEY,),("independent",),range(20,27))]
    table={():("MISSING","UNPROVEN"),(8,):("MATCH","REQUALIFIED"),
           (-8,):("MISMATCH","INVALID"),(8,-8):("CONFLICT","CONFLICT")}
    for key,role,t,cut,vals in product((KEY,old,other,version),("independent","echo"),
                                       range(18,29),range(20,29),table):
        allowed=any((key,role,t)==p and p[2]<=cut for p in lower)
        field,status=table[vals if allowed else ()]
        if status=="UNPROVEN" and cut<26:
            status="PENDING"
        rows=[(k,src,20,name,value) for k,src,_,name,value in base[:3]]+[row(role,"positive",v,key,t) for v in vals]
        got,f=audit(rows,cut=cut)
        if (got,f[("independent","positive")])!=(status,field):
            raise AssertionError((key,role,t,cut,vals,got,f))
        grid+=1
    print("SYNTHETIC ONLY: calibration evidence; no clock, interfaces, or device actions")
    print(f"PASS: {len(cases)+1} fixed cases; {grid} independent boot-scope contrasts")


if __name__ == "__main__":
    main()
