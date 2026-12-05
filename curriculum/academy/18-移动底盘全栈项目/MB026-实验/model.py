import json
from pathlib import Path

STATES=('00','01','10','11')
STEPS={
 ('00','01'): 1, ('01','11'): 1, ('11','10'): 1, ('10','00'): 1,
 ('01','00'):-1, ('11','01'):-1, ('10','11'):-1, ('00','10'):-1,
}

def decode(samples):
    last=None
    tally={'x4':0,'x2_A':0,'x1_A_rise':0,'legal':0,'repeat':0,'opposite':0,
           'explicit_gap':0,'bad_sample':0,'anchors':0}
    for state in samples:
        if state is None or state not in STATES:
            tally['explicit_gap' if state is None else 'bad_sample']+=1
            last=None
            continue
        if last is None:
            tally['anchors']+=1
        elif state==last:
            tally['repeat']+=1
        elif (last,state) not in STEPS:
            tally['opposite']+=1
        else:
            d=STEPS[last,state]
            tally['legal']+=1
            tally['x4']+=d
            if last[0]!=state[0]:
                tally['x2_A']+=d
                if state[0]=='1':
                    tally['x1_A_rise']+=d
        last=state
    tally['known_discontinuity']=bool(tally['opposite'] or tally['explicit_gap'] or tally['bad_sample'])
    return tally

def main():
    inp=json.loads(Path(__file__).with_name('cases.json').read_text())
    print(json.dumps({'cards':{k:decode(v) for k,v in inp.items()},'physical_edges_observed':False,'real_position_established':False},sort_keys=True))
if __name__=='__main__':
    main()
