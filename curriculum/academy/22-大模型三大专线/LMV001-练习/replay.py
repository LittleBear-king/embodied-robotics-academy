"""Deterministic offline one-axis evidence lab. Units: pixels, degrees, milliseconds."""
import json
import sys

CASES = ('nominal', 'jam', 'frozen_sensor', 'occluded', 'stale', 'tracker_swapped', 'transient', 'late')
GOAL = '让蓝点靠近画面中央，并连续保持三帧'
def episode(case):
    if case not in CASES:
        raise ValueError(case)
    pre = {'u_px': 60, 'center_px': 50, 'sensor_ms': -300 if case == 'stale' else 0,
           'received_ms': 0, 'blue_visible': True, 'pitch_deg': 0}
    candidate = (pre['u_px'] - pre['center_px']) * 2
    admit = 0 <= (0 - pre['sensor_ms']) <= 100 and abs(candidate) <= 25
    series = []
    for k in range(1, 7):
        deg = min(k * 5, candidate) if admit else 0
        if case == 'jam': deg = min(5, deg)
        if case == 'transient' and k >= 5: deg = 8
        pix = 60 - 0.5 * deg
        visible = not (case == 'occluded' and k >= 4)
        series.append(dict(sample_ms=k * 50, received_ms=k * 50 + (400 if case == 'late' else 0),
                           shaft_deg=0 if case == 'frozen_sensor' else deg,
                           # tracker ID is observed, not privileged simulator state
                           blue_id='other' if case == 'tracker_swapped' else 'blue',
                           observed_px=pix if visible else None))
    return dict(case=case, goal=GOAL, observation=pre, candidate_deg=candidate,
                gate=dict(accepted=admit, reason='ok' if admit else 'expired'),
                accepted_command_deg=candidate if admit else None, feedback=series)

def judge(e, cutoff=300):
    if not e['gate']['accepted']: return 'blocked'
    frames=[f for f in e['feedback'] if f['received_ms'] <= cutoff]
    if len(frames)<3: return 'unknown'
    tail=frames[-3:]
    if tail[-1]['sample_ms'] != 300 or [f['sample_ms'] for f in tail]!=[200,250,300]:
        return 'unknown'
    if any(f['observed_px'] is None or f['blue_id']!='blue' for f in tail): return 'unknown'
    screen=all(abs(f['observed_px']-50)<=1 for f in tail)
    shaft=all(abs(f['shaft_deg']-e['accepted_command_deg'])<=2 for f in tail)
    if screen != shaft: return 'disagree'
    return 'pass' if screen else 'miss'

if __name__=='__main__':
    expected=['pass','miss','disagree','unknown','blocked','unknown','miss','unknown']
    episodes=[episode(c) for c in CASES]
    outcomes=[judge(e) for e in episodes]
    if outcomes!=expected: raise AssertionError(outcomes)
    if len({e['candidate_deg'] for e in episodes})!=1: raise AssertionError('candidate not identical')
    if judge(episodes[-1],700)!='pass': raise AssertionError('late evidence lost')
    for e,o in zip(episodes,outcomes):
        print(json.dumps(dict(**e, verdict=o),ensure_ascii=False) if '--jsonl' in sys.argv else f"{e['case']:18} {e['candidate_deg']:3} {str(e['accepted_command_deg']):>4} {o}")
