from itertools import combinations, permutations, product

CATALOG = {"A": (2,1), "B": (3,4), "C": (2,1), "D": (1,2)}


def need(ok,label):
    if not ok:
        raise ValueError(label)


def compiled(left,right):
    need(type(left) is str and type(right) is str,"typed IDs")
    need(left in CATALOG and right in CATALOG and left != right,"distinct known IDs")
    p,m = CATALOG[left]
    q,n = CATALOG[right]
    return p+q,m-n


def possible(ids):
    need(type(ids) is tuple and len(ids)==2,"pair contract")
    return {compiled(l,r) for l,r in permutations(ids)}


def oracle(left,right):
    total = difference = 0
    for key,(page,mark) in CATALOG.items():
        selected = int(key==left) + int(key==right)
        direction = int(key==left) - int(key==right)
        total += page*selected
        difference += mark*direction
    return total,difference


def main():
    checked = 0
    for left,right in product(CATALOG,repeat=2):
        if left == right:
            continue
        output = compiled(left,right)
        need(output == oracle(left,right),"direct versus row accumulation")
        need(compiled(right,left)==(output[0],-output[1]),"role reversal")
        checked += 1
    for pair in combinations(CATALOG,2):
        need(possible(pair)=={oracle(*pair),oracle(*pair[::-1])},"unordered relation")
    need(possible(("A","B"))=={(5,-3),(5,3)},"two possible reports")
    need(possible(("A","C"))=={(4,0)},"one output, two assignments")
    need(compiled("A","B")==compiled("C","B"),"distinct inputs same output")
    for left,right in (("A","A"),("Z","A"),(1,"B")):
        try:
            compiled(left,right)
        except ValueError:
            continue
        raise RuntimeError("invalid input accepted")
    print("ordered reports independently compared:",checked)
    print("unordered pairs compared:",6)
    print("role reversal, hidden assignment, collision and invalid input: OK")


if __name__ == "__main__":
    main()
