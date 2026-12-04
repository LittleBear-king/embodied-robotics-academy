"""BF246: synthetic tick-indexed records; no hardware or network."""
import argparse
import csv
from pathlib import Path

PERIOD_MS = 10
REFERENCE = (0, 0, 0, 7, 1, 9, 2, 5, 5, 0, 8, 6, 1, 4, 4, 4)
TRIANGLE = (0, 1, 2, 3, 4, 3, 2, 1, 0)
LAGS = range(5)


def reference(pilot, delay):
    return {t: pilot[t-delay] if t >= delay else 0 for t in range(len(pilot))}


def compare(pilot, read, minimum=6):
    shared = [t for t in range(max(LAGS), len(pilot)) if read.get(t) is not None]
    if len(shared) < minimum:
        return 'insufficient', None, []
    if len({pilot[t] for t in shared}) < 2:
        return 'unexcited', None, []
    scores = [(d, len(shared), sum(abs(read[t] - pilot[t-d]) for t in shared))
              for d in LAGS]
    best = [d for d, _, score in scores if score == min(s for _, _, s in scores)]
    if len(best) != 1:
        return 'ambiguous', None, scores
    if min(s for _, _, s in scores) != 0:
        return 'no_exact_match', None, scores
    return 'estimate', best[0], scores


def probe(delay, gap):
    out = {}
    for s, u in enumerate(TRIANGLE):
        sign = 0 if s == 0 else (1 if u > TRIANGLE[s-1] else -1)
        out[s+delay] = u * 10 + (gap * sign if u in (1, 2, 3) else 0)
    return out


def branches(read, lag, period_ms=PERIOD_MS, clock_ok=True):
    if lag is None or period_ms != PERIOD_MS or not clock_ok:
        return 'blocked', []
    rows = []
    for u in (1, 2, 3):
        a, b = TRIANGLE.index(u), len(TRIANGLE)-1-TRIANGLE[::-1].index(u)
        up, down = read.get(a+lag), read.get(b+lag)
        before_up, before_down = read.get(a), read.get(b)
        rows.append((u, a, b, before_up, before_down,
                     None if before_up is None or before_down is None else before_up-before_down,
                     up, down, None if up is None or down is None else up-down))
    return 'partial' if any(r[-1] is None for r in rows) else 'complete', rows


def require(value, message):
    if not value:
        raise RuntimeError(message)


def run():
    cases = {
        'pure_delay': (REFERENCE, reference(REFERENCE, 2), probe(2, 0), True),
        'branch_gap': (REFERENCE, reference(REFERENCE, 2), probe(2, 2), True),
        'missing_down': (REFERENCE, reference(REFERENCE, 2), {**probe(2, 2), 8: None}, True),
        'bad_clock': (REFERENCE, reference(REFERENCE, 2), probe(2, 2), False),
        'constant': ((5,)*16, {t: 5 for t in range(16)}, None, True),
        'periodic': ((0, 1)*8, {t: t % 2 for t in range(16)}, None, True),
        'out_of_range': (REFERENCE, reference(REFERENCE, 5), None, True),
        'sparse': (REFERENCE, {4: 0, 7: 9}, None, True),
    }
    summaries, scores_all, pairs_all, raw, shots = [], [], [], [], []
    for name, (cmd, values, read, clock) in cases.items():
        status, lag, scores = compare(cmd, values)
        scores_all.extend((name, *row) for row in scores)
        paired, rows = branches(read, lag, clock_ok=clock) if read else ('not_applicable', [])
        pairs_all.extend((name,*row) for row in rows)
        summaries.append((name, status, lag, lag*PERIOD_MS if lag is not None else None, paired))
        raw.extend((name, s, u, values.get(s)) for s, u in enumerate(cmd))
        if read:
            shots.extend((name, s, TRIANGLE[s] if s < len(TRIANGLE) else None, read.get(s), clock)
                         for s in range(max(read)+1))
    expected = [('estimate',2,'complete'), ('estimate',2,'complete'),
                ('estimate',2,'partial'), ('estimate',2,'blocked'), ('unexcited',None,'not_applicable'),
                ('ambiguous',None,'not_applicable'), ('no_exact_match',None,'not_applicable'),
                ('insufficient',None,'not_applicable')]
    require([(s,d,p) for _,s,d,_,p in summaries] == expected, 'case disposition')
    require([row[-1] for row in pairs_all if row[0]=='pure_delay'] == [0,0,0], 'pure delay')
    require([row[-1] for row in pairs_all if row[0]=='branch_gap'] == [4,4,4], 'retained branches')
    require([row[-1] for row in pairs_all if row[0]=='missing_down'] == [4,None,4], 'mask')
    require(branches(probe(2,2), 2, period_ms=20) == ('blocked', []), 'sampling mismatch')
    return {
        'summary.csv': ('case,lag_status,lag_ticks,lag_ms,pair_status', summaries),
        'lag-scores.csv': ('case,lag_ticks,n,l1_sum', scores_all),
        'pairs.csv': ('case,level,up_source,down_source,up_raw,down_raw,raw_gap,up_aligned,down_aligned,aligned_gap', pairs_all),
        'pilot.csv': ('case,tick,cmd,read', raw),
        'probe.csv': ('case,tick,cmd,read,clock_ok', shots),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--new-dir', type=Path)
    args = parser.parse_args()
    result = run()
    if args.new_dir:
        args.new_dir.mkdir()
        for name, (header, rows) in result.items():
            with (args.new_dir / name).open('x', encoding='utf-8', newline='') as f:
                report = csv.writer(f, lineterminator='\n')
                report.writerow(header.split(','))
                report.writerows(rows)
    print('BF246: 8 cases, paired residuals 0/4, mismatch blocked')
