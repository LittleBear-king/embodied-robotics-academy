from itertools import product
from math import comb

COLORS = ("B","R")


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def capacity(m,last):
    return (m+(last=="B"))//2


def valid_prefix(n,k,prefix):
    if n < 0 or not 0 <= k <= n or len(prefix)>n or set(prefix)-set(COLORS):
        raise ValueError("invalid static paper puzzle")
    return "RR" not in prefix


def extendable(n,k,prefix):
    if not valid_prefix(n,k,prefix):
        return False
    m = n-len(prefix)
    last = prefix[-1:] or "B"
    need = k-prefix.count("R")
    return 0 <= need <= capacity(m,last)


def full_words(n,k,prefix, fixed=None):
    fixed = {} if fixed is None else fixed
    result=[]
    for tail in product(COLORS,repeat=n-len(prefix)):
        word=prefix+"".join(tail)
        if word.count("R")==k and "RR" not in word and all(word[i]==c for i,c in fixed.items()):
            result.append(word)
    return tuple(result)


def possible_counts(mode,last):
    if not mode:
        return {0}
    symbol=mode[0]
    allowed=COLORS if symbol=="?" else (symbol,)
    return {int(c=="R")+z for c in allowed
            if last+c!="RR" for z in possible_counts(mode[1:],c)}


def brute_counts(mode,last):
    options=[COLORS if c=="?" else (c,) for c in mode]
    return {p.count("R") for p in product(*options) if "RR" not in last+"".join(p)}


def count_formula(m,k,last):
    if not 0<=k<=capacity(m,last):
        return 0
    if m==0:
        return 1
    return comb(m-k+(last=="B"),k)


def main():
    check("unextendable local prefix",extendable(6,3,"BBB"),False)
    check("same counts different last B",extendable(6,3,"BRB"),True)
    check("same counts different last R",extendable(6,3,"BBR"),False)
    check("same state but previously invalid",extendable(6,3,"RRBB"),False)
    check("same state from legal prefix",extendable(6,3,"RBRB"),True)
    check("empty completion is one completion",full_words(0,0,""),("",))
    check("fixed terminal puzzle words",set(full_words(6,3,"")),
          {"RBRBRB","RBRBBR","RBBRBR","BRBRBR"})
    check("fixed fourth page with frozen prefix",full_words(6,3,"RB",{3:"R"}),("RBBRBR",))
    check("cannot change frozen second card",full_words(6,3,"RB",{1:"R"}),())
    check("forced center eliminates k=2",2 in possible_counts("?R?","B"),False)
    check("forced blue center allows k=2",2 in possible_counts("?B?","B"),True)

    prefix_cases=0
    for n in range(7):
        for k in range(n+1):
            for i in range(n+1):
                for w in product(COLORS,repeat=i):
                    prefix="".join(w)
                    check("independent legal suffix witness search",extendable(n,k,prefix),
                          bool(full_words(n,k,prefix)))
                    prefix_cases+=1
    mode_cases=0
    for m in range(5):
        for mode in product("BR?",repeat=m):
            mode="".join(mode)
            for e in COLORS:
                check("independent possible-count enumeration",possible_counts(mode,e),
                      brute_counts(mode,e))
                mode_cases+=1
    count_cases=0
    for m in range(7):
        for k in range(m+1):
            for e in COLORS:
                count=sum(tail.count("R")==k and "RR" not in e+"".join(tail)
                          for tail in product(COLORS,repeat=m))
                check("independent exact count",count,count_formula(m,k,e))
                count_cases+=1
    try:
        extendable(6,7,"")
    except ValueError as err:
        check("invalid puzzle rejection",str(err),"invalid static paper puzzle")
    else:
        raise ValueError("wrong paper problem accepted")
    print("HM052 offline finite paper suffix PASS")
    print(f"prefix feasibility cases={prefix_cases}; prescribed pattern cases={mode_cases}; exact count cases={count_cases}")
    print("frozen prefix, local false positive, fixed red, and empty-suffix witnesses PASS")


if __name__=="__main__":
    main()
