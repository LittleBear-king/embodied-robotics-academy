"""Exact synthetic configuration search; no external training or service I/O."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
import json


def winner_table(ma,mb):
    if not 1<=ma<=8 or not 1<=mb<=8:
        raise ValueError("bounded positive synthetic trial counts")
    counts=Counter()
    n=0
    for values in product((-1,1),repeat=ma+mb):
        a,b=max(values[:ma]),max(values[ma:])
        counts["A" if a>b else "B" if b>a else "tie"]+=1
        n+=1
    return tuple(F(counts[x],n) for x in ("A","B","tie"))


def selected_dev_fresh(configs,repeats):
    if not 1<=configs<=8 or not 1<=repeats or configs*repeats>12:
        raise ValueError("invalid enumeration size")
    n=0
    dev_total=fresh_total=F(0)
    for row in product((-1,1),repeat=configs*repeats):
        scores=[F(sum(row[i*repeats:(i+1)*repeats]),repeats) for i in range(configs)]
        chosen=max(range(configs),key=lambda i:scores[i])
        for fresh in (-1,1):
            dev_total+=scores[chosen]
            fresh_total+=fresh
            n+=1
    return dev_total/n,fresh_total/n,n


def random_hit(n,m,k):
    if not (n>0 and m>=0 and 0<=k<=n):
        raise ValueError("infeasible search space")
    return 1-F(n-k,n)**m


def interaction(cells):
    if set(cells)!={(0,0),(1,0),(0,1),(1,1)}:
        raise ValueError("four comparable, complete cells are required")
    return cells[1,1]-cells[1,0]-cells[0,1]+cells[0,0]


def staged(rows,keep,low,high):
    if not 0<keep<=len(rows) or not 0<low<high or len(set(r[0] for r in rows))!=len(rows):
        raise ValueError("need unique candidate IDs and valid staged budgets")
    # The final endpoint of a pruned candidate is only in this synthetic comparison oracle.
    early=sorted(rows,key=lambda r:(-r[1],r[0]))
    retained=early[:keep]
    selected=min(retained,key=lambda r:(-r[2],r[0]))
    exhaustive=min(rows,key=lambda r:(-r[2],r[0]))
    return {
        "winner":selected[0],"winner_full_score":selected[2],
        "oracle_winner":exhaustive[0],"oracle_score":exhaustive[2],
        "used_cost":len(rows)*low+len(retained)*(high-low),
        "exhaustive_cost":len(rows)*high,
        "pruned_ids":[r[0] for r in early[keep:]],
    }


def report():
    rows=(("A",8,8),("B",5,7),("C",2,12),("D",1,3))
    aa,bb,tie=winner_table(4,1)
    text=lambda a:list(map(str,a))
    return {
        "selection_development_fresh_cases":text(selected_dev_fresh(4,1)),
        "selection_two_repeats":text(selected_dev_fresh(4,2)),
        "unequal_trials_A_B_tie_A_split":text((aa,bb,tie,aa+tie/2)),
        "grid_hits_in_fixed_16":sum(x==7 for x,_ in product((0,4,8,12),repeat=2)),
        "random_hit_16":str(random_hit(16,16,1)),
        "factorial_interaction":interaction({(0,0):2,(1,0):3,(0,1):4,(1,1):8}),
        "staged":staged(rows,2,2,6),
        "scope":"exact synthetic decision ledger; no training, simulator, hardware or network",
    }


if __name__=="__main__":
    print(json.dumps(report(),ensure_ascii=False,sort_keys=True))
