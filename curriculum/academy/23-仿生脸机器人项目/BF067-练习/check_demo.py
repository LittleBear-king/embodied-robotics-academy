"""Independent fixed checks for the synthetic ledger."""
import itertools
import json
from pathlib import Path
import sys

EXPECTED = {
 'rigid_locked': ('metric_preserved_sample',[16,9,25,5,5,8],[]),
 'rigid_shift': ('metric_preserved_sample',[16,9,25,5,5,8],[]),
 'rigid_turn': ('metric_preserved_sample',[16,9,25,5,5,8],[]),
 'deform_visible': ('distance_changed',[20,9,17,8,4,5],['AB','BC','AM','BM','CM']),
 'render_twin': ('metric_preserved_sample',[16,9,25,5,5,8],[]),
 'render_scale': ('metric_preserved_sample',[16,9,25,5,5,8],[]),
 'deform_hidden': ('distance_changed',[20,9,17,8,4,5],['AB','BC','AM','BM','CM']),
 'inner_only': ('distance_changed',[16,9,25,8,8,5],['AM','BM','CM']),
 'missing_middle': ('unknown_missing',[16,9,25,None,None,None],[]),
 'partial_witness': ('distance_changed',[20,9,17,None,None,None],['AB','BC']),
 'mirror': ('orientation_changed',[16,9,25,5,5,8],[]),
 'two_edges_trap': ('distance_changed',[16,9,1,5,5,2],['BC','CM']),
 'wrong_layer': ('wrong_layer',[20,9,17,8,4,5],[]),
}

def require(ok, message):
    if not ok:
        raise SystemExit(message)

def alternate(nodes, names):
    lookup={}
    for (i,a),(j,b) in itertools.combinations(enumerate(nodes),2):
        lookup['ABCM'[i]+'ABCM'[j]]=None if None in a+b else (
            sum(c*c for c in a+b)-2*sum(x*y for x,y in zip(a,b)))
    return [lookup[k] for k in names]

def main():
    path=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    data=json.loads(path.read_text(encoding='utf-8'))
    names=['AB','AC','BC','AM','BM','CM']
    require(data['lesson']=='BF067' and data['synthetic'] is True and data['unit']=='abstract_L','meta')
    require(data['rest']==[[0,0],[4,0],[0,3],[2,1]] and data['node_ids']==list('ABCM'),'identity')
    require(data['pairs']==names and data['command_anchor_delta']==[[0,0],[0,2],[0,0]],'contract')
    rows={r['id']:r for r in data['cases']}
    require(list(rows)==list(EXPECTED) and len(data['cases'])==len(rows),'coverage')
    for k,(v,m,e) in EXPECTED.items():
        r=rows[k]
        require((r['verdict'],r['model_d2'],r['changed_edges'])==(v,m,e),k+' fixed')
        require(alternate(r['nodes'],names)==m,k+' model coordinate check')
        require(alternate(r['drawn_nodes'],names)==r['drawn_d2'],k+' rendered coordinate check')
        require(r['source']==('renderer_not_model' if k=='wrong_layer' else 'observed_model_v1'),k+' source')
    a,b,c=(rows[n] for n in ('deform_visible','render_twin','deform_hidden'))
    require(a['drawn_nodes']==b['drawn_nodes'] and a['nodes']!=b['nodes'],'false positive')
    require(a['nodes']==c['nodes'] and a['drawn_nodes']!=c['drawn_nodes'],'false negative')
    require(c['drawn_nodes']==data['rest'] and rows['rigid_locked']['marker_delta']==b['marker_delta']==[0,2],'marker versus geometry')
    require(rows['inner_only']['marker_delta']==[0,0],'interior without marker motion')
    p=rows['mirror']['nodes']
    require(p==[[0,0],[-4,0],[0,3],[-2,1]],'mirror provenance')
    print('BF067: 13 synthetic cards, independent coordinate and baseline checks passed')

if __name__=='__main__':
    main()
