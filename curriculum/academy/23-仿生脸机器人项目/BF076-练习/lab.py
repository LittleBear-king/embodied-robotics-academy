"""Teaching-only evidence ledger. No author data, media, devices or downloads."""
from argparse import ArgumentParser
import json
from pathlib import Path

ROWS=[
 ('author_alignment','author_test','author_platform','cite_only','local_clock_and_geometry'),
 ('author_preference','author_test','author_perception','cite_only','local_protocol_no_rating'),
 ('metadata_only','repository_listing','named_archive','inventory_only','byte_and_schema_inspection'),
 ('alignment_replay','synthetic_replay','paper_fixture','method_only','physical_anchor_and_device'),
 ('same_slots','paper_assertion','unobserved_local','not_tested','local_paired_trace'),
 ('wrong_endpoint','synthetic_replay','paper_send_log','not_transferable','local_presented_event'),
]
A=[10,11,12,13]
ANCH=[100,104,108,112]
GOOD=[100,104,108,112]
LATE=[102,106,110,114]
PART=[100,None,108,112]

def metric(b,c):
    r=[None if y is None else y-x for x,y in zip(b,c)]
    ok=[abs(v) for v in r if v is not None]
    return dict(residual=r,scored=len(ok),planned=len(b),sum_abs=sum(ok))

def generate():
    return dict(lesson='BF076',synthetic=True,author_archive_read=False,
               local_testing=False,human_evaluation=False,
               matrix=[dict(zip(('id','author_or_origin','endpoint','locally_reproducible','missing'),r)) for r in ROWS],
               replay={'enqueue':A,'present_anchor':ANCH,'timely':GOOD,'late':LATE,'missing':PART,
                       'timely_metric':metric(ANCH,GOOD),'late_metric':metric(ANCH,LATE),
                       'missing_metric':metric(ANCH,PART),
                       'enqueue_only':'unknown_presentation','geometry':'not_tested'})

def main():
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path)
    d=p.parse_args().new_dir
    s=json.dumps(generate(),indent=2,sort_keys=True)+'\n'
    if d:
        d.mkdir()
        (d/'report.json').write_text(s,encoding='utf-8')
    else: print(s,end='')
if __name__=='__main__': main()
