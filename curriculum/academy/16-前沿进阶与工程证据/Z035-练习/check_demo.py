import argparse
import json
from pathlib import Path


def row(bits, margins):
    return {'pass': [z == '1' for z in bits], 'margins': margins.split()}


def require(expr, name):
    if not expr:
        raise SystemExit('failed: '+name)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('report', type=Path)
    r = json.loads(parser.parse_args().report.read_text(encoding='utf-8'))
    require(set(r)=={'model','fixed','intervals','grid','interval_grid'} and
            r['model']=='paper-circular-coulomb-v1', 'contract')
    hand = [row('111','1 7 2'), row('011','-1 1 1'), row('001','-3 -9 0'),
            row('011','-6/5 0 3/5'), row('111','0 0 0'), row('000','-1 -7 -1'),
            None, row('111','0 0 0'), row('000','-1 -1 -1'), row('000','-1 -1 -1'),
            None, row('011','-2 4 2'), row('000','-13/2 -147/4 -11/2')]
    require(r['fixed']==hand,'hand exact fixed cards')
    require(r['intervals']==['mixed','all','none','all','mixed',None,None,None],'hand interval cards')
    # In coordinates scaled by four, the normal cross-section is r=n.
    # Independently sweep the vertical slice of the disk using integer
    # ordinate enumeration, and use support lines for both polygons.
    expected = []
    for n in range(13):
        for x in range(-16,17,2):
            allowed_y = {b for b in range(-16,17,2) if x*x+b*b<=n*n}
            for y in range(-16,17,2):
                inner = all(a*x+b*y<=n for a,b in [(1,1),(1,-1),(-1,1),(-1,-1)])
                exact = y in allowed_y
                outer = -n<=x<=n and -n<=y<=n
                require((not inner or exact) and (not exact or outer),'nested geometry')
                expected.append([inner,exact,outer])
    require(r['grid']==expected,'spatial slice enumeration')
    # On these discrete cards all transitions are monotone in the integer
    # normal coordinate. Classify by the actual pattern across all levels.
    scans = []
    for lo in range(7):
        for hi in range(lo,7):
            for x in range(-5,6):
                for y in range(-5,6):
                    possible = [n for n in range(lo,hi+1) if x*x+y*y<=n*n]
                    scans.append('none' if not possible else 'all' if
                                 len(possible)==hi-lo+1 else 'mixed')
    require(r['interval_grid']==scans,'independent threshold scan')
    print('Z035 PASS: 13 fixed, 8 interval, %d spatial, %d interval grid' %
          (len(expected),len(scans)))


if __name__ == '__main__':
    main()
