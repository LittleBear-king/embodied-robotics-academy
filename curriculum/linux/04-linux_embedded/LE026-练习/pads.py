import json
from pathlib import Path


def load():
    return json.loads(Path(__file__).with_name('pad.json').read_text(encoding='utf-8'))


def audit(doc, name):
    row = doc['declarations'][name]
    key = [doc['revision'], doc['round'], doc['phase'], row['pad'], 'pad']
    hits = [o[-1] for o in doc['observations'] if o[:-1] == key]
    level = hits[0] if len(hits) == 1 else None
    answer = dict(pad=row['pad'], mux=row['mux'], direction=row['direction'],
                  polarity=row['polarity'], level=level, drive=None, input_logic=None,
                  observation='matched' if len(hits) == 1 else
                  ('ambiguous' if hits else 'missing'), check=None)
    if row['mux'] != 'gpio':
        answer['check'] = 'not-gpio'
        return answer
    if row['polarity'] not in ('high', 'low'):
        answer['check'] = 'invalid-polarity'
        return answer
    inverted = row['polarity'] == 'low'
    if row['direction'] == 'in':
        if 'logical' in row:
            answer['check'] = 'invalid-input-request'
        else:
            answer['drive'] = 'input'
            if level in ('low', 'high'):
                answer['input_logic'] = int((level == 'high') ^ inverted)
            answer['check'] = 'input-only'
        return answer
    logical = row.get('logical')
    if row['direction'] != 'out' or type(logical) is not int or logical not in (0, 1):
        answer['check'] = 'invalid-output-request'
        return answer
    requested_high = bool(logical) ^ inverted
    if row['drive'] == 'open-drain' and requested_high:
        answer.update(drive='release', check='no-fixed-prediction')
    elif row['drive'] in ('open-drain', 'push-pull'):
        expected = 'high' if requested_high else 'low'
        answer.update(drive='drive-' + expected,
                      check=('no-level-evidence' if level not in ('high', 'low')
                             else 'match' if level == expected else 'mismatch'))
    else:
        answer['check'] = 'unknown-drive'
    return answer


if __name__ == '__main__':
    doc = load()
    for name in doc['declarations']:
        print(name, json.dumps(audit(doc, name), sort_keys=True))
