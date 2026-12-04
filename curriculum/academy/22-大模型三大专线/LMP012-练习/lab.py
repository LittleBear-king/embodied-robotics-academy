"""Synthetic dense decoder parameter ledger; integer-only shapes."""
from math import prod
import json

def model(d, heads, kv_heads, inter, blocks, vocab, tied=True, gated=True, bits=16):
    vals=(d,heads,kv_heads,inter,blocks,vocab,bits)
    if not all(type(x)is int and x>0 for x in vals) or d%heads or heads%kv_heads:
        raise ValueError("invalid model shape")
    hd=d//heads; kd=kv_heads*hd
    layer={"q":(d,d),"k":(kd,d),"v":(kd,d),"o":(d,d),
           "up":(inter,d),"down":(d,inter),"norm_a":(d,),"norm_b":(d,)}
    if gated:layer["gate"]=(inter,d)
    common={"embedding":(vocab,d),"final_norm":(d,)}
    if not tied:common["lm_head"]=(vocab,d)
    def table(group):
        out={}
        for name,s in group.items():
            n=prod(s)
            out[name]=dict(shape=s,parameters=n,raw_bytes=(n*bits+7)//8)
        return out
    a,b=table(layer),table(common)
    def total(name):return blocks*sum(x[name] for x in a.values())+sum(x[name] for x in b.values())
    return dict(layers=blocks,head_dim=hd,kv_dim=kd,per_layer=a,one_off=b,tied=tied,
                raw_bytes=total("raw_bytes"),parameters=total("parameters"))

if __name__=="__main__":
    print(json.dumps({name:model(16,4,kv,32,3,100,tied=t,gated=g,bits=bits)
      for name,kv,t,g,bits in [("base",2,True,True,16),("untied",2,False,True,16),
                             ("full_heads",4,True,True,16),("toy_packed",2,True,True,4)]},indent=2))
