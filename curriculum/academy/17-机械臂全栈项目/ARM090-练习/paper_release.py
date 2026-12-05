from dataclasses import dataclass
from itertools import product

@dataclass(frozen=True)
class Interpreter:
    artifact: str
    reads: frozenset[str]
    config: str
    conservative: bool

@dataclass(frozen=True)
class Record:
    key: tuple[str,str,str]
    proved_key: tuple[str,str,str] | None
    schema: str
    config: str
    evidence: tuple[bool | None,bool | None,bool | None]
    printed: str

@dataclass(frozen=True)
class Contract:
    candidate: str
    fallback: str
    config: str

@dataclass(frozen=True)
class Rehearsal:
    restored_artifact: str
    independently_witnessed: bool
    no_execution: bool

@dataclass(frozen=True)
class Review:
    status: str
    issues: frozenset[str]

def complete(record):
    return record.proved_key==record.key and all(x is True for x in record.evidence)

def view(version,record):
    if record.schema not in version.reads or version.config!=record.config:
        return 'unreadable'
    if record.proved_key!=record.key:
        return 'pending'
    enough = (all(x is True for x in record.evidence) if version.conservative else
              all(x is not False for x in record.evidence))  # intentionally flawed toy comparator
    return 'success' if enough else 'pending'

def well_formed(r):
    return (isinstance(r.key,tuple) and len(r.key)==3
            and all(isinstance(x,str) and x.strip() for x in r.key)
            and (r.proved_key is None or
                 (isinstance(r.proved_key,tuple) and len(r.proved_key)==3
                  and all(isinstance(x,str) and x.strip() for x in r.proved_key)))
            and r.printed in ('pending','problem','success')
            and isinstance(r.evidence,tuple) and len(r.evidence)==3
            and all(x is None or type(x) is bool for x in r.evidence))

def assess(contract,new,old,latest,recovered,rehearsal):
    issues=set()
    latest,recovered=tuple(latest),tuple(recovered)
    if (new.artifact,old.artifact)!=(contract.candidate,contract.fallback) or new.artifact==old.artifact:
        issues.add('wrong_artifacts')
    if (new.config,old.config)!=(contract.config,contract.config):
        issues.add('wrong_config')
    if (rehearsal.restored_artifact!=contract.fallback or rehearsal.independently_witnessed is not True
           or rehearsal.no_execution is not True):
        issues.add('rehearsal_unproved')
    if not latest or any(not well_formed(r) for r in latest+recovered):
        return Review('hold',frozenset(issues|{'bad_archive'}))
    if (len({r.key for r in latest})!=len(latest)
        or len({r.key for r in recovered})!=len(recovered)):
        issues.add('bad_archive')
    if latest!=recovered:
        issues.add('changed_archive')
    for r in latest+recovered:
        if r.config!=contract.config:
            issues.add('wrong_config')
        if any(view(v,r)=='unreadable' for v in (new,old)):
            issues.add('unreadable_archive')
        if r.printed=='success' and not complete(r):
            issues.add('unproved_success_in_archive')
    key=('paper-item','hold','era-1')
    for label,v in (('candidate',new),('fallback',old)):
        if not v.reads:
            issues.add('unreadable_archive')
        for schema in v.reads:
            for evidence in product((None,False,True),repeat=3):
                for witnessed_key in (None,key,('other','hold','era-1')):
                    toy=Record(key,witnessed_key,schema,v.config,evidence,'pending')
                    status=view(v,toy)
                    if status=='success' and not complete(toy):
                        issues.add('unsound_'+label)
                    if complete(toy) and status!='success':
                        issues.add('unusable_'+label)
    return Review('hold' if issues else 'paper_eligible',frozenset(issues))
