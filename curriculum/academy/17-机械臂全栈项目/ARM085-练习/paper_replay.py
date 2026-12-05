from dataclasses import dataclass

@dataclass(frozen=True)
class Manifest:
    era: str = 'paper-era'
    model: str = 'two-paper-links-v1'
    age: int = 3

@dataclass(frozen=True)
class Row:
    name: str
    kind: str
    visible: int
    order: int
    sampled: int | None = None
    angles: tuple[int,int] | None = None
    era: str = 'paper-era'

def project(events, manifest=Manifest()):
    """Returns causal paper views; never reads a real clock or controls anything."""
    if manifest.model != 'two-paper-links-v1' or type(manifest.age) is not int or manifest.age < 0:
        raise ValueError('unsupported classroom manifest')
    rows, keys, ids = tuple(events), set(), set()
    for r in rows:
        if (not isinstance(r.name,str) or not r.name.strip() or r.name in ids
            or r.kind not in ('intent','sample','cut') or r.era != manifest.era
            or any(type(x) is not int or x < 0 for x in (r.visible,r.order))
            or (r.visible,r.order) in keys):
            raise ValueError('invalid replay identity or order')
        ids.add(r.name)
        keys.add((r.visible,r.order))
        if r.kind=='cut':
            if r.sampled is not None or r.angles is not None:
                raise ValueError('cut is not a measurement')
        elif (type(r.sampled) is not int or not 0 <= r.sampled <= r.visible
              or not isinstance(r.angles,tuple) or len(r.angles)!=2
              or any(type(a) is not int or not 0<=a<4 for a in r.angles)):
            raise ValueError('invalid paper payload')
    current=None
    for r in sorted(rows,key=lambda x:(x.visible,x.order)):
        if r.kind=='sample':
            if current is None or r.sampled >= current.sampled:
                current=r
        elif r.kind=='cut':
            used = current if current is not None and r.visible-current.sampled <= manifest.age else None
            yield r.name, used.name if used else None, used.angles if used else None

def geometry(q):
    a,b=q
    ux=(1,0,-1,0)
    uy=(0,1,0,-1)
    j=(a+b)%4
    return 2*ux[a]+ux[j],2*uy[a]+uy[j]

def geometry_reader(events,manifest=Manifest()):
    return tuple((cut,source,geometry(q) if q is not None else None)
                 for cut,source,q in project(events,manifest))

def classroom_sil(events,manifest=Manifest()):
    return tuple((cut,source, 'unobserved' if q is None else
                  'paper_nonnegative' if geometry(q)[0]>=0 else 'paper_negative')
                 for cut,source,q in project(events,manifest))
