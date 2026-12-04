from itertools import product

GEN = 7


def replay(rows, start=10):
    value = start
    commits = 0
    receipts = {}
    statuses = []
    for era, key, operation, arg in rows:
        if era != GEN:
            statuses.append(("OTHER_GENERATION", None))
            continue
        body = operation, arg
        if key in receipts:
            past_body, result = receipts[key]
            statuses.append(("REPLAY", result) if body == past_body else ("CONFLICT", None))
            continue
        if operation not in ("SET", "ADD"):
            statuses.append(("UNSUPPORTED", None))
            continue
        value = arg if operation == "SET" else value + arg
        commits += 1
        receipts[key] = body, value
        statuses.append(("APPLIED", value))
    return value, commits, tuple(statuses)


def main():
    def a(key="a", op="ADD", n=2, gen=GEN):
        return gen,key,op,n

    fixed = [
        (replay([]),(10,0,())),
        (replay([a()]),(12,1,(("APPLIED",12),))),
        (replay([a(),a()]),(12,1,(("APPLIED",12),("REPLAY",12)))),
        (replay([a(),a("b")]),(14,2,(("APPLIED",12),("APPLIED",14)))),
        (replay([a(),a(n=3)]),(12,1,(("APPLIED",12),("CONFLICT",None)))),
        (replay([a(),a(op="SET",n=2)]),(12,1,(("APPLIED",12),("CONFLICT",None)))),
        (replay([a(gen=6),a()]),(12,1,(("OTHER_GENERATION",None),("APPLIED",12)))),
        (replay([a(),a(gen=6)]),(12,1,(("APPLIED",12),("OTHER_GENERATION",None)))),
        (replay([a(op="SET"),a(op="SET")]),(2,1,(("APPLIED",2),("REPLAY",2)))),
        (replay([a(op="SET"),a("b","SET")]),(2,2,(("APPLIED",2),("APPLIED",2)))),
        (replay([a(op="SET"),a("b","SET",8),a(op="SET")]),
         (8,2,(("APPLIED",2),("APPLIED",8),("REPLAY",2)))),
        (replay([a(),a("b"),a()]),(14,2,(("APPLIED",12),("APPLIED",14),("REPLAY",12)))),
        (replay([a(op="BAD"),a()]),(12,1,(("UNSUPPORTED",None),("APPLIED",12)))),
        (replay([a(),a(op="BAD")]),(12,1,(("APPLIED",12),("CONFLICT",None)))),
        (replay([a(n=0),a(n=0)]),(10,1,(("APPLIED",10),("REPLAY",10)))),
    ]
    for i,(got,want) in enumerate(fixed,1):
        if got != want:
            raise AssertionError((i,got,want))

    grid=0
    for n in range(5):
        for rows in product(list(product((6,7),("a","b"),("SET","ADD"),(1,2))),repeat=n):
            first = [i for i,row in enumerate(rows)
                     if row[0] == GEN and not any(p[:2]==row[:2] for p in rows[:i])]
            expected = 10
            applied = {}
            for i in first:
                _,_,op,arg=rows[i]
                expected={"SET":arg,"ADD":expected+arg}[op]
                applied[i]=expected
            derived=[]
            for i,row in enumerate(rows):
                if row[0] != GEN:
                    derived.append(("OTHER_GENERATION",None))
                    continue
                j=next(k for k in first if rows[k][:2]==row[:2])
                derived.append(("CONFLICT",None) if row!=rows[j] else
                               ("APPLIED" if j==i else "REPLAY",applied[j]))
            got=replay(rows)
            want=expected,len(first),tuple(derived)
            if got!=want:
                raise AssertionError((rows,got,want))
            grid+=1
    print("SYNTHETIC ONLY: fictional counter ledger; no devices, clocks, or frames")
    print(f"PASS: {len(fixed)} fixed cases; {grid} independent operation histories")


if __name__ == "__main__":
    main()
