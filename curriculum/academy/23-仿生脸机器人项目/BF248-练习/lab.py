"""BF248: deterministic synthetic features and routing; no devices or network."""
import argparse
import csv
from pathlib import Path

CASES = {
    'nominal': [(4, 2, 95, 95), (5, 2, 90, 96), (7, 2, 99, 99)],
    'occlusion': [(4, 2, 95, 95), (5, 2, 92, 92), (None, 2, 12, 99),
                  (4, 2, 95, 95), (4, 2, 92, 95), (5, 2, 95, 95)],
    'extreme_high_conf': [(4, 2, 95, 95), (5, 2, 95, 95), (10, 2, 99, 99),
                          (6, 2, 96, 97), (6, 2, 96, 97)],
    'joint_outside': [(4, 2, 95, 95), (4, 2, 95, 95), (7, 5, 99, 99)],
    'low_min': [(4, 2, 79, 99), (4, 2, 80, 80), (4, 2, 80, 80)],
    'interrupted': [(4, 2, 95, 95), (None, 2, 30, 99), (4, 2, 95, 95),
                    (10, 2, 99, 99), (4, 2, 95, 95), (4, 2, 95, 95)],
    'malformed': [(4, 2, 95, 95), (4, 2, 95, 95), (4, 2, 101, 95)],
}


def inspect(a, b, qa, qb):
    if any(type(q) is not int or not 0 <= q <= 100 for q in (qa, qb)):
        return 'invalid_feature', None, None
    if a is None or b is None:
        return 'missing_observation', min(qa, qb), None
    if type(a) is not int or type(b) is not int:
        return 'invalid_feature', None, None
    support = 2 <= a <= 7 and 1 <= b <= 5 and a+b <= 9
    low = min(qa, qb) < 80
    reason = ('low_quality_and_unsupported' if low and not support else
              'low_quality' if low else 'outside_support' if not support else 'eligible')
    return reason, min(qa, qb), support


def run():
    routes, stimuli, summary = [], [], []
    for case, frames in CASES.items():
        streak = used = 0
        for t, (a, b, qa, qb) in enumerate(frames):
            stimuli.append((case,t,a,b,qa,qb))
            reason, quality, domain = inspect(a,b,qa,qb)
            streak = min(2, streak+1) if reason == 'eligible' else 0
            use_candidate = streak == 2
            used += use_candidate
            routes.append((case,t,reason,quality,domain,streak,
                           'candidate' if use_candidate else 'baseline',
                           2*a+b if use_candidate else 3,
                           'ready' if use_candidate else 'recovering' if streak else 'rejected',
                           'candidate' if quality is not None and quality >= 80 else 'baseline'))
        summary.append((case,len(frames),used,len(frames)-used))
    expected = {
        'nominal': 'BCC', 'occlusion': 'BCBBCC', 'extreme_high_conf':'BCBBC',
        'joint_outside':'BCB', 'low_min':'BBC', 'interrupted':'BBBBBC', 'malformed':'BCB',
    }
    for case, pattern in expected.items():
        if ''.join(r[6][0].upper() for r in routes if r[0]==case) != pattern:
            raise RuntimeError('routing regression: '+case)
    if inspect(10, 2, 79, 99)[0] != 'low_quality_and_unsupported':
        raise RuntimeError('combined reason lost')
    if inspect(4, 2.0, 95, 95)[0] != 'invalid_feature':
        raise RuntimeError('numerical contract lost')
    return {
        'stimuli.csv': ('case,tick,opening,aux,quality_opening,quality_aux', stimuli),
        'routes.csv': ('case,tick,reason,min_quality,in_support,streak,route,selected_value,state,confidence_only_ablation', routes),
        'summary.csv': ('case,frames,candidate_frames,baseline_frames', summary),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--new-dir', type=Path)
    args = parser.parse_args()
    result = run()
    if args.new_dir:
        args.new_dir.mkdir()
        for name,(columns,rows) in result.items():
            with (args.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                writer=csv.writer(f,lineterminator='\n')
                writer.writerow(columns.split(','))
                writer.writerows(rows)
    print('BF248: 7 isolated cases; occlusion and unsupported high confidence fall back')
