"""Synthetic KV payload ledger; independent logical and replicated physical totals."""
from dataclasses import dataclass
import json
@dataclass(frozen=True)
class Layer:
    q_heads:int
    kv_heads:int
    key_dim:int
    value_dim:int
    key_bytes:int
    value_bytes:int
    copies:int=1

def ledger(layers,n):
    if type(n)!=int or n<0:raise ValueError("invalid cached positions")
    rows=[]
    for i,l in enumerate(layers):
        if any(type(v)!=int or v<1 for v in vars(l).values()) or l.q_heads%l.kv_heads:
            raise ValueError("invalid teaching layer")
        k=l.kv_heads*l.key_dim*l.key_bytes
        v=l.kv_heads*l.value_dim*l.value_bytes
        rows.append(dict(layer=i,key_per_token=k,value_per_token=v,bytes_per_token=k+v,
            logical=n*(k+v),replicated=n*(k+v)*l.copies))
    return dict(positions=n,rows=rows,logical=sum(x["logical"] for x in rows),
                replicated=sum(x["replicated"] for x in rows))
if __name__=="__main__":
    print(json.dumps({label:ledger([Layer(8,h,64,64,b,b)]*4,1024)
                 for label,h,b in [("full_heads",8,2),("grouped_heads",2,2),("one_byte",2,1)]},indent=2))
