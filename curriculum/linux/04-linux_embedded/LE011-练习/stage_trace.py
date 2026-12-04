"""Classify observations from the fixed fictional LE011 handout."""
import json
from pathlib import Path

STAGES = ('reset-entry', 'rom-select', 'handoff', 'next-entry')
MEDIA = {'0': 'media-a', '1': 'media-b'}


def load_cases():
    return json.loads(Path(__file__).with_name('cases.json').read_text(encoding='utf-8'))


def classify(case):
    prediction = None
    if case['reset'] == 'power-on' and case['pin']['at'] == 'sample-window':
        prediction = MEDIA.get(case['pin']['value'])
    elif case['reset'] == 'warm' and case['retained']['source'] == 'validated-latch-note':
        saved = case['retained']['mode']
        if saved in MEDIA.values():
            prediction = saved
    observed = []
    selected = None
    last_seq, last_stage = -1, -1
    for event in case['events']:
        stage = event['stage']
        if stage not in STAGES or event['run'] != case['run']:
            raise ValueError('unsupported stage or mismatched run')
        rank = STAGES.index(stage)
        if type(event['seq']) is not int or event['seq'] <= last_seq or rank <= last_stage:
            raise ValueError('non-increasing sequence or stage')
        last_seq, last_stage = event['seq'], rank
        observed.append(stage)
        if stage == 'rom-select':
            selected = event['mode']
            if selected not in MEDIA.values():
                raise ValueError('unsupported selected mode')
    warnings = ()
    if prediction is not None and selected is not None and prediction != selected:
        warnings = ('predicted and observed selection differ',)
    return dict(prediction=prediction, selected=selected,
                observations=tuple(observed), warnings=warnings)


if __name__ == '__main__':
    for name, case in load_cases().items():
        row = classify(case)
        seen = ','.join(row['observations']) or 'none-captured'
        print(name, row['prediction'] or 'unknown', row['selected'] or 'unknown', seen,
              '; '.join(row['warnings']) or 'no-conflict-observed')
