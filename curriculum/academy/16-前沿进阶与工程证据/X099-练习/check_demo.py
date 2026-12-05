from json import loads
from pathlib import Path
from sys import argv

closed=['claim','limits','oracle','protocol','result','roster','runner']
paper=(
 ('clean','mock_ready',[],closed),
 ('reordered','mock_ready',[],closed),
 ('unlisted_required','reject',['closure_not_listed'],None),
 ('missing_payload','reject',['missing_payload'],None),
 ('digest_mismatch','reject',['digest'],None),
 ('wrong_protocol','reject',['wrong_edition'],None),
 ('internal_dependency','reject',['visibility'],None),
 ('surprise_extra','reject',['outside_allowlist','unexpected_included'],None),
 ('cycle','reject',['cycle'],None),
 ('duplicate_key','reject',['duplicate'],None),
 ('not_replayed','replay_pending',['needs_fresh_replay'],closed),
)
keys=('id','state','reasons','closure')
want={'cases':[dict(zip(keys,r)) for r in paper],'actual_release':False}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=want:
    raise SystemExit('X099 independent paper oracle mismatch')
print('X099 independent paper oracle passed')
