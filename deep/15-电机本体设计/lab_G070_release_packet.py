"""Paper-only supplier packet audit. No external communication, actions or approval."""
from copy import deepcopy

TARGET={'drawing':'D2','material':'M2','feature_rev':'S2'}
FEATURES={'A','B','C'}
BASE={'manifest':TARGET.copy(),
      'drawings':{'D2':{'created_for':'M2'}},
      'material_cert':{'material':'M2','drawing':'D2'},
      'change':{'old':'D1','new':'D2','status':'approved_in_toy_case','scope':'packet'},
      'samples':[('A','S2','covered'),('B','S2','covered'),('C','S2','covered')]}

def audit(packet):
    issues={}
    if packet.get('manifest')!=TARGET:
        issues['manifest']='wrong_or_missing'
    k=packet.get('drawings',{}).get(TARGET['drawing'])
    if k is None or k.get('created_for')!=TARGET['material']:
        issues['drawing']='wrong_or_missing_binding'
    if packet.get('material_cert')!={'material':'M2','drawing':'D2'}:
        issues['material_cert']='wrong_or_missing_binding'
    if packet.get('change')!={'old':'D1','new':'D2','status':'approved_in_toy_case','scope':'packet'}:
        issues['change_review']='wrong_or_missing_scope_or_status'
    covered={feature for feature, rev, status in packet.get('samples',[])
             if rev==TARGET['feature_rev'] and status=='covered'}
    gaps=FEATURES-covered
    # Independent per-feature witness of coverage; duplicates cannot fill another key.
    for need in FEATURES:
        assert (need not in gaps)==any(f==need and r==TARGET['feature_rev'] and s=='covered'
                                       for f,r,s in packet.get('samples',[]))
    if gaps:
        issues['sample_gap']=tuple(sorted(gaps))
    return issues

def main():
    assert audit(BASE)=={}
    x=deepcopy(BASE)
    x['material_cert']['drawing']='D1'
    x['change']['scope']='different_task'
    x['samples']=[('A','S2','covered'),('A','S2','covered'),('C','S1','covered')]
    assert audit(x)=={'material_cert':'wrong_or_missing_binding',
                      'change_review':'wrong_or_missing_scope_or_status',
                      'sample_gap':('B','C')}
    y=deepcopy(BASE)
    y['samples']=[('A','S2','covered'),('B','S2','unknown'),('C','S2','covered')]
    assert audit(y)=={'sample_gap':('B',)}
    assert audit(dict(BASE,drawings={}))=={'drawing':'wrong_or_missing_binding'}
    print('PASS: synthetic revision links, scoped review, duplicate/non-current/missing coverage')
    print('No external sending, actual drawing, supplier, sampling terms or production approval.')

if __name__=='__main__':
    main()
