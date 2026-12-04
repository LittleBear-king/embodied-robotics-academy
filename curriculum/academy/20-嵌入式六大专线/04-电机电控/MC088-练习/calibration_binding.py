"""Synthetic version binding lint. No files, clocks, network, or devices."""
from dataclasses import dataclass, replace
from hashlib import sha256
from itertools import product

@dataclass(frozen=True)
class Identity:
    motor: str
    mount: str
    model: str
    firmware: str

@dataclass(frozen=True)
class Record:
    identity: Identity
    content: bytes
    digest: str
    ticket: str
    schema: str

def inspect(current, record, expected_ticket):
    if (not record or not expected_ticket or
        any(getattr(obj,key) is None for obj in (current,record.identity)
            for key in ('motor','mount','model','firmware'))):
        return 'UNKNOWN'
    if record.schema!='paper-1':
        return 'SCHEMA'
    if sha256(record.content).hexdigest()!=record.digest:
        return 'INTEGRITY'
    if record.identity!=current:
        return 'MISMATCH'
    if record.ticket!=expected_ticket:
        return 'UNCONFIRMED'
    return 'CANDIDATE_ONLY'

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

good=Identity('unit-a','assembly-1','kind-x','build-1')
data=b'synthetic constant sheet'
sample=Record(good,data,sha256(data).hexdigest(),'receipt-A','paper-1')
eq(inspect(good,sample,'receipt-A'),'CANDIDATE_ONLY')
eq(inspect(replace(good,motor='unit-b'),sample,'receipt-A'),'MISMATCH')
eq(inspect(replace(good,mount='assembly-2'),sample,'receipt-A'),'MISMATCH')
eq(inspect(replace(good,firmware='build-2'),sample,'receipt-A'),'MISMATCH')
eq(inspect(replace(good,motor=None),sample,'receipt-A'),'UNKNOWN')
eq(inspect(good,None,'receipt-A'),'UNKNOWN')
eq(inspect(good,sample,None),'UNKNOWN')
eq(inspect(good,replace(sample,content=b'Synthetic constant sheet'),'receipt-A'),'INTEGRITY')
eq(inspect(good,replace(sample,ticket='old-ticket'),'receipt-A'),'UNCONFIRMED')
eq(inspect(good,replace(sample,schema='paper-2'),'receipt-A'),'SCHEMA')
eq(inspect(good,replace(sample,identity=replace(good,model='kind-y')),'receipt-A'),'MISMATCH')

# Independent finite decision table keyed by set of true qualification symbols.
priority={0:'SCHEMA',1:'INTEGRITY',2:'MISMATCH',3:'UNCONFIRMED',4:'CANDIDATE_ONLY'}
count=0
for digest_ok,schema_ok,ticket_ok,*matches in product((0,1),repeat=7):
    current=Identity(*(val if bit else 'other'
                     for val,bit in zip(('unit-a','assembly-1','kind-x','build-1'),matches)))
    case=replace(sample,digest=sample.digest if digest_ok else 'other',
                 schema='paper-1' if schema_ok else 'paper-2',
                 ticket='receipt-A' if ticket_ok else 'old-ticket')
    passed={i for i,flag in enumerate((schema_ok,digest_ok,all(matches),ticket_ok)) if flag}
    failed=set(range(5))-passed
    eq(inspect(current,case,'receipt-A'),priority[min(failed)])
    count+=1
print(f'MC088: 11 fixed cases, {count} independent binding contrasts; same model/new unit rejected')
