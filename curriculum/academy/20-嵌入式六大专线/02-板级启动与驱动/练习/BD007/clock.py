"""Strict synthetic candidate clock tree; no hardware access."""
from fractions import Fraction

def resolve(table, node, evidence, stack=()):
    if node in stack:
        raise ValueError("cycle")
    entry=table.get(node)
    if entry is None: return None
    kind,a,b=entry
    if kind=='source':
        if a<=0: raise ValueError("frequency")
        return Fraction(a) if b in evidence else None
    if kind=='divide':
        if b<=0: raise ValueError("divider")
        parent=resolve(table,a,evidence,(*stack,node))
        return None if parent is None else parent/b
    raise ValueError("unsupported node")

CRYSTAL={'input':('source',8000000,'xtal-ready'),'cpu':('divide','input',1),'bus':('divide','cpu',2)}
BYPASS={'input':('source',12000000,'external-ready'),'cpu':('divide','input',1),'bus':('divide','cpu',2)}
if __name__=='__main__':
    for name,tree in [('crystal',CRYSTAL),('bypass',BYPASS)]:
        print(name, resolve(tree,'bus',{'external-ready'}))
