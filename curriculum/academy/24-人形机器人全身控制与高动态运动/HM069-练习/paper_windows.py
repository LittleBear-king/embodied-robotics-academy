"""Exact reconstruction checks for parallel static paper summaries."""
from collections import defaultdict
from itertools import product

PAPER = (2,1,4,0,3,5,2,6)
ALTERNATIVE = (1,2,3,1,2,6,1,7)
MISSING_EDGE_ALTERNATIVE = (2,1,4,0,4,4,3,5)
HAND_WINDOWS = ((0,2),(2,4),(4,6),(6,8))
EYE_WINDOWS = ((1,3),(3,5),(5,7))
BODY_WINDOWS = ((0,4),(4,8))


def require(valid, reason):
    if not valid:
        raise RuntimeError(reason)


def tally(row, windows):
    return tuple(sum(row[a:b]) for a,b in windows)


def summaries(row):
    return tuple(tally(row, windows) for windows in (HAND_WINDOWS,EYE_WINDOWS,BODY_WINDOWS))


def adjacent(row):
    return tuple(a+b for a,b in zip(row,row[1:]))


def join(hand, eye, body):
    if (len(hand),len(eye),len(body)) != (4,3,2):
        raise ValueError("missing summary windows")
    h1,h2,h3,h4 = hand
    if body != (h1+h2,h3+h4):
        raise ValueError("coarse tally conflicts with fine windows")
    e1,e2,e3 = eye
    return h1,e1,h2,e2,h3,e3,h4


def chain(sums, first):
    row = [first]
    for value in sums:
        row.append(value-row[-1])
    return tuple(row)


def prefixed(sums, first):
    prefix = [0,first]
    for j,value in enumerate(sums):
        prefix.append(prefix[j]+value)
    return tuple(b-a for a,b in zip(prefix,prefix[1:]))


def anchored(sums, index, value):
    row = [0]*(len(sums)+1)
    row[index] = value
    for j in range(index-1,-1,-1):
        row[j] = sums[j]-row[j+1]
    for j in range(index,len(sums)):
        row[j+1] = sums[j]-row[j]
    return tuple(row)


def main():
    hand,eye,body = summaries(PAPER)
    require((hand,eye,body) == ((3,4,8,8),(5,3,7),(7,16)), "fixed worksheet")
    s = join(hand,eye,body)
    require(s == adjacent(PAPER) == (3,5,4,3,8,7,8), "window alignment")
    allowed = [chain(s,z) for z in range(s[0]+1) if min(chain(s,z)) >= 0]
    require([x[0] for x in allowed] == [0,1,2] and ALTERNATIVE in allowed,
            "nonnegative integers")
    for row in allowed:
        require(row == prefixed(s,row[0]) and summaries(row) == (hand,eye,body),
                "both chain and cumulative checks")
        require(sum(row) == 23 and row.index(max(row)) == 7, "identified summaries")
    require(all(anchored(s,i,v) == PAPER for i,v in enumerate(PAPER)), "anchor any cell")
    require(body[0]-hand[0] == s[2], "recover missing within-block window")
    h,e,b = summaries(MISSING_EDGE_ALTERNATIVE)
    require((h,e[0],e[2],b) == (hand,eye[0],eye[2],body)
            and e[1] != eye[1], "missing cross-block window")
    try:
        join(hand,eye,(8,16))
    except ValueError:
        pass
    else:
        raise RuntimeError("accepted a contradictory coarse tally")
    require(chain((0,0,0),0) == (0,0,0,0) and min(chain((0,0,0),1)) < 0,
            "nonnegative boundary")

    buckets = defaultdict(set)
    for row in product(range(3),repeat=4):
        buckets[adjacent(row)].add(row)
    cases = 0
    for sums in product(range(5),repeat=3):
        candidate = {chain(sums,z) for z in range(3)
                     if all(0 <= x <= 2 for x in chain(sums,z))}
        require(candidate == buckets[sums], ("brute forward", sums))
        require(all(row == prefixed(sums,row[0]) for row in candidate),
                "prefix independence")
        cases += 1
    print("PAPER first_candidates=0,1,2 total=23 anchor_cell_4=0 unique=true")
    print(f"PASS small_summary_cases={cases} enumerated_source_rows=81")


if __name__ == "__main__":
    main()
