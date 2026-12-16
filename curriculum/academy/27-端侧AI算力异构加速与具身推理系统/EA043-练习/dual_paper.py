from itertools import permutations, product

TEXT = (("plan",1,"A","leaf","left"), ("plan",1,"B","leaf","right"),
        ("plan",2,"A","ring","left"), ("plan",1,"C","ring","right"))
VISUAL = (("plan",1,"B","leaf","right"), ("plan",2,"A","ring","right"),
          ("plan",1,"A","leaf","left"), ("plan",2,"C","ring","right"))


def need(test,label):
    if not test:
        raise ValueError(label)


def index(rows):
    out={}
    for row in rows:
        key, payload = row[:3], row[3:]
        need(len(payload)==2 and payload[0] in ("leaf","ring")
             and payload[1] in ("left","right"),"bad payload")
        need(key not in out,"duplicate key")
        out[key]=payload
    return out


def compare(text, visual):
    a,b=index(text),index(visual)
    out=[]
    for key in sorted(set(a)|set(b)):
        if key not in a:
            state="visual-only"
        elif key not in b:
            state="text-only"
        else:
            state="equal" if a[key]==b[key] else "conflict"
        out.append((key,state))
    return out


def oracle(text,visual):
    stable=sorted({row[:3] for row in text+visual})
    out=[]
    for key in stable:
        p=next((r[3:] for r in text if r[:3]==key),None)
        q=next((r[3:] for r in visual if r[:3]==key),None)
        state={(True,False):"visual-only",(False,True):"text-only",
               (False,False):"equal" if p==q else "conflict"}[p is None,q is None]
        out.append((key,state))
    return out


def main():
    report=compare(TEXT,VISUAL)
    expected=[(("plan",1,"A"),"equal"),(("plan",1,"B"),"equal"),
              (("plan",1,"C"),"text-only"),(("plan",2,"A"),"conflict"),
              (("plan",2,"C"),"visual-only")]
    need(report==expected and report==oracle(TEXT,VISUAL),"hand rows")
    for key,state in report:
        print(*key,state)
    for a,b in product(permutations(TEXT),permutations(VISUAL)):
        need(compare(a,b)==report,"permutation")
    for t,v,label in ((TEXT+(TEXT[0],),VISUAL,"duplicate key"),
                      (TEXT,VISUAL+(VISUAL[0],),"duplicate key"),
                      (TEXT[:-1]+(("plan",1,"C","ring","unknown"),),VISUAL,"bad payload")):
        try:
            compare(t,v)
        except ValueError as exc:
            need(str(exc)==label,"wrong reason")
        else:
            raise ValueError("invalid record accepted")
    need(all(a[:3]!=b[:3] for a,b in zip(TEXT,VISUAL)),"position control")
    print("576 two-branch orderings; 5 hand rows; 4 controls")


if __name__=="__main__":
    main()
