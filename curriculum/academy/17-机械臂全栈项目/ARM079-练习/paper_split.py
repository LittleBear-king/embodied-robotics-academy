from dataclasses import dataclass

@dataclass(frozen=True)
class Episode:
    name: str
    source: str
    batch: str
    fixture: str
    first: int
    last: int

def split(records, cut=4, gap=1):
    if type(cut) is not int or type(gap) is not int or gap < 0:
        raise ValueError('invalid day boundary')
    records = tuple(records)
    parents = {}
    lookup = {}

    def root(x):
        while parents[x] != x:
            parents[x] = parents[parents[x]]
            x = parents[x]
        return x

    for r in records:
        if (any(not isinstance(k,str) or not k.strip() for k in
                (r.name,r.source,r.batch,r.fixture)) or r.name in parents
                or type(r.first) is not int or type(r.last) is not int
                or r.first > r.last):
            raise ValueError('bad synthetic provenance')
        parents[r.name] = r.name
        for axis, v in enumerate((r.source,r.batch,r.fixture)):
            representative = lookup.setdefault((axis,v),r.name)
            parents[root(r.name)] = root(representative)

    components = {}
    for r in records:
        components.setdefault(root(r.name),[]).append(r)
    result = []
    for rows in components.values():
        mask = {'train' if x.last < cut-gap else
                'review' if x.first >= cut+gap else 'buffer' for x in rows}
        if len(mask) > 1:
            bucket = 'withheld_mixed'
        else:
            name, = mask
            bucket = name if name != 'buffer' else 'withheld_buffer'
        result.append((tuple(sorted(r.name for r in rows)), bucket))
    return tuple(sorted(result))
