"""BF251: generated geometric markers, no people, images, or emotion detector."""
import argparse
import csv
from pathlib import Path

# case, left anchor, left marker, right anchor, right marker, independent fictional script
# Coordinates are vertical, upward positive. Reference offset is 5 on both sides.
CASES=(
 ('raised_surprise_scene',10,18,12,20,'剧情安排是意外通知'),
 ('raised_signal_scene',10,18,12,20,'排练安排是示意开始'),
 ('raised_no_context',10,18,12,20,None),
 ('translated',16,21,18,23,'剧情安排是意外通知'),
 ('one_side_only',10,18,12,17,'排练安排是示意开始'),
 ('occlusion',10,None,12,20,'剧情安排是意外通知'),
 ('no_marker',10,None,12,None,None),
 ('small_raise',10,16,12,18,None),
 ('lowered',10,12,12,14,None),
)
REFERENCE=5
MIN_RAISE=2


def visual(anchor,marker):
    if anchor is None or marker is None:
        return None,None
    offset=marker-anchor-REFERENCE
    return offset, offset>=MIN_RAISE


def combine(l,r):
    if l is None or r is None:
        return 'bilateral_unknown'
    if l and r:
        return 'bilateral_raise'
    if l != r:
        return 'unilateral_raise'
    return 'no_raise_threshold'


def run():
    observations,hypotheses=[],[]
    for case,la,lm,ra,rm,script in CASES:
        lv,lb=visual(la,lm);rv,rb=visual(ra,rm)
        observed=combine(lb,rb)
        observations.append((case,lv,rv,lb,rb,observed))
        hypotheses.append((case,script,'fictional_prompt' if script else 'none',
                           'unverified' if script else 'not_proposed','',
                           'surprised' if observed=='bilateral_raise' else ''))
    expected=('bilateral_raise','bilateral_raise','bilateral_raise',
              'no_raise_threshold','unilateral_raise','bilateral_unknown',
              'bilateral_unknown','no_raise_threshold','no_raise_threshold')
    if tuple(row[-1] for row in observations)!=expected or any(r[4] for r in hypotheses):
        raise RuntimeError('evidence contract regression')
    if len({r[1] for r in hypotheses[:3]})!=3:
        raise RuntimeError('counterfactual scripts collapsed')
    return {
        'markers.csv': ('case,left_anchor,left_marker,right_anchor,right_marker,fictional_script',CASES),
        'observations.csv': ('case,left_delta,right_delta,left_raise,right_raise,visual_label',observations),
        'interpretations.csv': ('case,script_context,source,interpretation_status,verified_emotion,bad_rule_ablation',hypotheses),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--new-dir',type=Path)
    a=p.parse_args()
    report=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(header,rows) in report.items():
            with (a.new_dir/name).open('x',encoding='utf8',newline='') as f:
                cw=csv.writer(f,lineterminator='\n')
                cw.writerow(header.split(','))
                cw.writerows(rows)
    print('BF251: 9 geometric records; 0 verified emotions; context kept separate')
