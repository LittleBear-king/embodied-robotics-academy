from itertools import product

DOMAIN = tuple(product(range(4), repeat=2))
TITLES = "ABCDE"
RULES = (
    lambda x,y:x>=2, lambda x,y:x<=1,
    lambda x,y:y>=2, lambda x,y:y<=1,
    lambda x,y:x+y<=1,
)


def need(condition,message):
    if not condition:
        raise ValueError(message)


def brute(mask):
    return {p for p in DOMAIN if all(f(*p) for j,f in enumerate(RULES) if mask>>j&1)}


def names(mask):
    return "".join(c for i,c in enumerate(TITLES) if mask>>i&1)


def main():
    all_mask=(1<<len(TITLES))-1
    transposed=[sum((1<<i) for i,f in enumerate(RULES) if f(*p)) for p in DOMAIN]
    truth={m:bool(brute(m)) for m in range(all_mask+1)}
    for m,ok in truth.items():
        need(ok==any(p&m==m for p in transposed),"check row scan versus truth masks")
    cores={m for m,ok in truth.items() if not ok
           and all(truth[m^(1<<i)] for i in range(5) if m>>i&1)}
    need({names(m) for m in cores}=={"AB","CD","AE","CE"},"fixed minimal cores")
    reopen={d for d in truth if truth[all_mask^d] and
            all(not truth[all_mask^(d^(1<<i))] for i in range(5) if d>>i&1)}
    independent={d for d in truth if all(d&c for c in cores)
                 and all(not all((d^(1<<i))&c for c in cores) for i in range(5) if d>>i&1)}
    need(reopen==independent,"reopen witnesses and independent core hitting")
    need({names(d) for d in reopen}=={"AC","ADE","BCE","BDE"},"fixed minimal releases")
    need(brute(all_mask^5)=={(0,0),(0,1),(1,0)},"saved feasible witness set")
    need(not any(truth[all_mask^(1<<i)] for i in range(5)),"single removal never enough")
    print("independent subset checks:",len(truth))
    print("minimal conflicting groups:", *sorted(names(m) for m in cores))
    print("minimal paper release groups:", *sorted(names(d) for d in reopen))


if __name__=="__main__":
    main()
