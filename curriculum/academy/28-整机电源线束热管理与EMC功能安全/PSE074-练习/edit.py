from collections import deque
from itertools import product

LETTERS = "ab"


def check(x,y):
    if any(type(s) is not str or set(s)-set(LETTERS) for s in (x,y)):
        raise ValueError("not a fictional paper ribbon")


def prefixes(x,y):
    check(x,y)
    d = [[i+j for j in range(len(y)+1)] for i in range(len(x)+1)]
    for i,a in enumerate(x,1):
        for j,b in enumerate(y,1):
            d[i][j] = min(d[i-1][j]+1,d[i][j-1]+1,d[i-1][j-1]+int(a!=b))
    return d[-1][-1]


def material_strings(x,y):
    check(x,y)
    todo = deque([(x,0)])
    done = {x}
    limit = len(x)+len(y)
    while todo:
        s,d = todo.popleft()
        if s==y:
            return d
        near = {s[:i]+s[i+1:] for i in range(len(s))}
        near |= {s[:i]+a+s[i+1:] for i in range(len(s)) for a in LETTERS if a != s[i]}
        if len(s)<limit:
            near |= {s[:i]+a+s[i:] for i in range(len(s)+1) for a in LETTERS}
        for t in sorted(near-done):
            done.add(t)
            todo.append((t,d+1))
    raise RuntimeError("paper vocabulary has no route")


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def main():
    for a,b,s in [("","",0),("ab","ba",2),("aba","ba",1),("aaaa","aaa",1),
                  ("aaa","bab",2),("abba","baab",3)]:
        require(prefixes(a,b)==material_strings(a,b)==s,"worked case")
    words = ["".join(w) for n in range(5) for w in product(LETTERS,repeat=n)]
    pairs = 0
    for a,b in product(words,repeat=2):
        t = prefixes(a,b)
        require(t == material_strings(a,b)==prefixes(b,a), "dual exact and symmetry")
        require(abs(len(a)-len(b))<=t<=max(len(a),len(b)), "length bounds")
        require((t==0)==(a==b), "identity")
        pairs += 1
    for a,b in [(None,""),("c","a"),(1,"a"),("ab","a b")]:
        for f in (prefixes,material_strings):
            try:
                f(a,b)
            except ValueError:
                pass
            else:
                raise RuntimeError("bad alphabet")
    print(f"PSE074 fictional ribbons={len(words)} pairs={pairs}")
    print("worked=6 malformed=4 same exact minimum")


if __name__ == "__main__":
    main()
