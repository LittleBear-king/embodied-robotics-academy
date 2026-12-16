"""DH084: exact modes of invented paper words, offline only."""
from collections import deque
from itertools import combinations, product


ALPH = "ABCD"
PAIRS = tuple(combinations(ALPH,2))


def check(ok, why):
    if not ok:
        raise ValueError(why)


def relation(pairs):
    directed = set(pairs)
    for a,b in directed:
        check(a in ALPH and b in ALPH and len(a)==len(b)==1 and a!=b,
              "not an independent pair")
        check((b,a) in directed,"unsymmetrical relation")
    return directed


def both(pairs):
    return relation(tuple(pairs)+tuple((b,a) for a,b in pairs))


def signature(word, ind):
    check(all(x in ALPH for x in word),"unknown paper label")
    return (tuple(word.count(x) for x in ALPH),
            tuple("".join(x for x in word if x==a or x==b)
                  for a,b in PAIRS if (a,b) not in ind))


def canonical(word, ind):
    out = []
    while word:
        eligible = [(a,j) for j,a in enumerate(word)
                    if all((c,a) in ind for c in word[:j])]
        a,j = min(eligible)
        out.append(a)
        word = word[:j]+word[j+1:]
    return "".join(out)


def neighbors(word, ind):
    for j,(a,b) in enumerate(zip(word,word[1:])):
        if (a,b) in ind:
            yield word[:j]+b+a+word[j+2:]


def graph(words, ind):
    index = {}
    for word in words:
        if word in index:
            continue
        # The words arrive lexicographically. The first vertex of a component
        # is therefore its lexicographically smallest representative.
        todo = deque([(word,0)])
        index[word] = word
        cap = len(word)*(len(word)-1)//2
        while todo:
            cur, dist = todo.popleft()
            check(dist<=cap,"constructive swap bound")
            for nxt in neighbors(cur,ind):
                if nxt not in index:
                    index[nxt] = word
                    todo.append((nxt,dist+1))
                else:
                    check(index[nxt] == word,"inconsistent component")
    return index


def local_descent(word, ind):
    return tuple(v for v in neighbors(word,ind) if v<word)


def reject(fn, why):
    try:
        fn()
    except ValueError as e:
        check(str(e)==why,("wrong reason",str(e)))
    else:
        raise ValueError("invalid contract accepted")


def main():
    paper = both((("A","B"),("B","C"),("C","D")))
    blocked = both((("B","C"),("C","D")))
    all_free = both(PAIRS)
    fixed = relation(())
    check(signature("ABC",paper)==signature("BAC",paper),"allowed swap")
    check(signature("ABC",paper)!=signature("CBA",paper),"same counts not enough")
    check(signature("AD",paper)!=signature("DA",paper),"specific dependent projection")
    check(signature("AB",paper)==signature("BA",paper) and
          signature("AB",blocked)!=signature("BA",blocked),"contract version")
    check(not local_descent("BCA",paper) and not local_descent("CAB",paper) and
          canonical("CAB",paper)==canonical("BCA",paper)=="BCA","local descent trap")
    check("CBA" in tuple(neighbors("CAB",paper)) and
          "BCA" in tuple(neighbors("CBA",paper)),"actual two-edge witness")
    check(signature("AB",paper)==signature("BA",paper) and
          signature("A",paper)!=signature("B",paper),"cropping not invariant")
    reject(lambda: relation((("A","B"),)),"unsymmetrical relation")
    reject(lambda: relation((("A","A"),)),"not an independent pair")
    reject(lambda: signature("T",paper),"unknown paper label")
    words_checked = 0
    by_contract = []
    for ind in (paper,blocked,all_free,fixed):
        modes = 0
        for n in range(7):
            words = tuple(map("".join,product(ALPH,repeat=n)))
            by_graph = graph(words,ind)
            from_rep = {}
            from_sig = {}
            for word in words:
                key = signature(word,ind)
                rep = by_graph[word]
                check(from_rep.setdefault(rep,key)==key,"different signatures in component")
                check(from_sig.setdefault(key,rep)==rep,"signature spans split components")
                check(canonical(word,ind)==rep,"greedy representative differs")
                words_checked += 1
            modes += len(from_sig)
        by_contract.append(modes)
    print(f"paper-only contracts=4 words={words_checked} named=10")
    print("modes by contract:", *by_contract)


if __name__ == "__main__":
    main()
