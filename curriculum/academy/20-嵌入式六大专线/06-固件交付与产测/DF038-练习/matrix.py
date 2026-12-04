from itertools import product

MATRIX = {
    ('OLD','V1'): 'READ',
    ('OLD','V2'): 'NO_READ',
    ('NEW','V1'): 'UNKNOWN',
    ('NEW','V2'): 'READ',
}

def decide(confirmed, old_view, new_view, complete, source_exact=True):
    reader = 'NEW' if confirmed else 'OLD'
    slot = new_view if confirmed else old_view
    if not source_exact or slot is None or confirmed and not complete:
        return (reader,'VIEW_UNPROVEN')
    return (reader, MATRIX.get((reader,slot),'UNKNOWN'))

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    fixed = (
        ((False,'V2','V2',True), ('OLD','NO_READ')),
        ((False,'V1','V2',False), ('OLD','READ')),
        ((False,'V1','V2',True), ('OLD','READ')),
        ((True,'V1','V2',True), ('NEW','READ')),
        ((True,'V1','V2',False), ('NEW','VIEW_UNPROVEN')),
        ((True,'V1','V1',True), ('NEW','UNKNOWN')),
        ((False,None,'V2',True), ('OLD','VIEW_UNPROVEN')),
        ((False,'V1','V2',True,False), ('OLD','VIEW_UNPROVEN')),
    )
    for args,want in fixed:
        check(decide(*args),want)
    states = (None,'V1','V2')
    plain = ('VIEW_UNPROVEN','READ','NO_READ')
    updated = ('VIEW_UNPROVEN','UNKNOWN','READ')
    count = 0
    for commit, old, new, done, bind in product((False,True),range(3),range(3),(False,True),(False,True)):
        want = (('OLD','NEW')[commit], (updated[new] if commit else plain[old]) if bind and (not commit or done) else 'VIEW_UNPROVEN')
        check(decide(commit,states[old],states[new],done,bind),want)
        count += 1
    print(f'PASS fixed={len(fixed)} independent={count} synthetic_only')

if __name__=='__main__':
    main()
