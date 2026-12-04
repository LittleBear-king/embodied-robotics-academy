"""BF249: invented group labels and binary glyphs only. No external data."""
import argparse
import csv
from itertools import combinations
from pathlib import Path

# id, invented identity, globally scoped session, declared background, origin, 3x5 glyph
BASE = (
    ('a0','P0','S0','B0','O0','10001/01100/00000'),
    ('a1','P0','S0','B0','O1','00011/10000/00010'),
    ('b0','P1','S1','B1','O2','10000/00101/00010'),
    ('b1','P1','S2','B2','O3','10101/11000/00011'),
    ('c0','P2','S3','B3','O4','00100/11000/01011'),
    ('c1','P2','S3','B3','O5','00001/10100/01011'),
    ('d0','P3','S4','B4','O6','01110/00001/10011'),
    ('d1','P3','S4','B4','O7','00101/11111/01000'),
)
SETS = dict(zip((r[0] for r in BASE), ('train',)*4+('test',)*4))


def mirror(x):
    return '/'.join(row[::-1] for row in x.split('/'))


def audit(records, splits):
    if (len({r[0] for r in records}) != len(records) or
        {r[0] for r in records} != set(splits) or
        set(splits.values()) != {'train','test'}):
        return [('invalid_partition','','')]
    if any(any(not v for v in r[:5]) or len(r[5].split('/')) != 3 or
           any(len(row) != 5 or set(row)-{'0','1'} for row in r[5].split('/'))
           for r in records):
        return [('invalid_record','','')]
    found = []
    for a,b in combinations(records,2):
        if splits[a[0]] == splits[b[0]]:
            continue
        for i,label in enumerate(('identity','session','background','origin'),1):
            if a[i] == b[i]:
                found.append((label,a[0],b[0]))
        if a[5] == b[5]:
            found.append(('exact_glyph',a[0],b[0]))
        elif a[5] == mirror(b[5]):
            found.append(('mirror_glyph',a[0],b[0]))
    return found


def alter(id, index, value):
    return tuple(r[:index]+(value,)+r[index+1:] if r[0]==id else r for r in BASE)


def run():
    fixtures = {
        'clean': (BASE, SETS, set()),
        'same_identity_new_session': (BASE,{**SETS,'b1':'test'},{'identity'}),
        'same_session_other_identity': (alter('c0',2,'S1'), SETS, {'session'}),
        'same_background_other_groups': (alter('c0',3,'B2'),SETS,{'background'}),
        'renamed_origin': (alter('d0',4,'O1'),SETS,{'origin'}),
        'mirror_renamed_origin': (alter('d0',5,mirror(BASE[0][5])),SETS,{'mirror_glyph'}),
        'exact_renamed_origin': (alter('d0',5,BASE[1][5]),SETS,{'exact_glyph'}),
        'unknown_identity': (alter('c0',1,''),SETS,{'invalid_record'}),
        'empty_test': (BASE,dict.fromkeys(SETS,'train'),{'invalid_partition'}),
    }
    stimuli, findings, summary = [], [], []
    for case,(records, splits, kinds) in fixtures.items():
        found=audit(records,splits)
        if {x[0] for x in found} != kinds:
            raise RuntimeError('fixture mismatch '+case)
        stimuli.extend((case,splits[r[0]],*r) for r in records)
        findings.extend((case,*x) for x in found)
        summary.append((case,len(records),sum(s=='train' for s in splits.values()),
                        sum(s=='test' for s in splits.values()),len(found),
                        'eligible' if not found else 'blocked'))
    return {
        'manifest.csv': ('case,split,id,identity,session,background,origin,glyph',stimuli),
        'findings.csv': ('case,reason,left,right',findings),
        'summary.csv': ('case,rows,train,test,findings,status',summary),
    }


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--new-dir',type=Path)
    args=parser.parse_args()
    report=run()
    if args.new_dir:
        args.new_dir.mkdir()
        for name,(header,data) in report.items():
            with (args.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                writer=csv.writer(f,lineterminator='\n')
                writer.writerow(header.split(','))
                writer.writerows(data)
    print('BF249: 9 partitions; 1 eligible, 8 blocked; no model score')
