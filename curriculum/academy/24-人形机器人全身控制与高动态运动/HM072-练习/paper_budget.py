"""Exact, static classroom print-budget mathematics."""
from itertools import product

BOOK = (((1,0),(3,4),(5,6)), ((1,0),(2,3),(4,7)), ((2,0),(4,5),(6,8)))


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def best_table(groups, limit):
    # States store score and all variant-ID tuples, not just one guessed plan.
    previous = [(0,{()}) for _ in range(limit+1)]
    for options in groups:
        following = []
        for budget in range(limit+1):
            best = None
            tied = set()
            for key,(cost,points) in enumerate(options):
                if cost > budget:
                    continue
                old_score,old_plans = previous[budget-cost]
                if old_score is None:
                    continue
                score = old_score+points
                if best is None or score > best:
                    best,tied = score,set()
                if score == best:
                    tied.update(plan+(key,) for plan in old_plans)
            following.append((best,tied))
        previous = following
    return previous


def plans(groups):
    result = []
    for keys in product(*(range(len(g)) for g in groups)):
        entries = [group[k] for group,k in zip(groups,keys)]
        result.append((sum(c for c,v in entries),sum(v for c,v in entries),keys))
    return result


def independent(all_plans,budget):
    choices = [(score,keys) for cost,score,keys in all_plans if cost <= budget]
    if not choices:
        return None,set()
    maximum = max(score for score,keys in choices)
    return maximum,{keys for score,keys in choices if score == maximum}


def main():
    table = best_table(BOOK,16)
    require(table[3] == (None,set()), "hard minimum")
    require(table[4] == (0,{(0,0,0)}), "base qualifies")
    require(table[8] == (9,{(1,0,1)}), "eight units")
    require(table[9] == (12,{(1,1,1),(0,2,1)}), "nine units ties")
    require(table[10] == (12,{(1,1,1),(0,2,1),(1,0,2)}), "ten units ties")
    require(table[15] == table[16] == (21,{(2,2,2)}), "fully printed")
    require(best_table((((1,0),(4,5)),),2)[2] == (0,{(0,)}), "unspent budget")
    all_plans = plans(BOOK)
    for budget,row in enumerate(table):
        require(row == independent(all_plans,budget), ("full paper",budget))
    lessons = 0
    comparisons = len(table)
    for extras in product(tuple(product((1,2),(1,2,3))),repeat=3):
        groups = tuple(((1,0),(1+d,v)) for d,v in extras)
        report = best_table(groups,10)
        bruteforce = plans(groups)
        for budget,row in enumerate(report):
            require(row == independent(bruteforce,budget), ("variant", extras, budget))
            comparisons += 1
        lessons += 1
    print("PAPER minimum=4 budget8=9 budget9=12 ties9=2 budget10=12 ties10=3")
    print(f"PASS classroom_variants={lessons} capacity_comparisons={comparisons}")


if __name__ == "__main__":
    main()
