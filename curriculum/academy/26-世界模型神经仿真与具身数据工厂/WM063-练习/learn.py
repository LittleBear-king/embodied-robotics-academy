from fractions import Fraction as F
from itertools import product
import torch

SEED=8203
FEATURES=(("x",0),("v",0),("u",0))
HELD=((F(-3,2),-1,1),(F(1,2),1,0),(F(3,2),-1,1),
      (F(5,2),1,-1),(F(7,2),0,1))
REF=(F(-3,2),F(3,2),F(2),F(4),F(7))

def need(ok,message):
    if not ok: raise ValueError(message)

def oracle(x,v,u):
    return x+v+u+max(F(0),x-F(1))

def validate(cols):
    need(all(t<=0 for _,t in cols),"FUTURE_FEATURE")
    need(cols==FEATURES,"FEATURE_SCHEMA")

def tensors(rows):
    validate(FEATURES)
    x=torch.tensor([[float(a),float(b),float(c)] for a,b,c in rows],dtype=torch.float64)
    y=torch.tensor([float(oracle(*r)) for r in rows],dtype=torch.float64)
    return x,y

def predict(model,x):
    return x.sum(dim=1)+model(x).flatten()

def main():
    need(torch.__version__=="2.7.1+cpu","locked CPU build")
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(SEED)
    train=tuple((F(x),v,u) for x,v,u in product(range(-2,5),(-1,0,1),(-1,0,1)))
    need(not(set(train)&set(HELD)),"split")
    need(tuple(oracle(*r) for r in HELD)==REF,"paper anchors")
    try:
        validate(FEATURES+(("x_next",1),))
    except ValueError as exc:
        need(str(exc)=="FUTURE_FEATURE","wrong negative reason")
    else:
        raise RuntimeError("future channel accepted")
    x,y=tensors(train)
    h,t=tensors(HELD)
    model=torch.nn.Sequential(torch.nn.Linear(3,8),torch.nn.ReLU(),torch.nn.Linear(8,1)).double()
    with torch.no_grad():
        untrained=(predict(model,h)-t).abs().mean().item()
        nominal=(h.sum(dim=1)-t).abs().mean().item()
    opt=torch.optim.Adam(model.parameters(),lr=.025)
    for step in range(1001):
        opt.zero_grad(set_to_none=True)
        loss=torch.mean((predict(model,x)-y)**2)
        if step in (0,200,600,1000):
            print("step",step,"train_mse=%.8f"%loss.item())
        if step<1000:
            loss.backward()
            opt.step()
    with torch.no_grad():
        fitted=(predict(model,h)-t).abs().mean().item()
    need(fitted<.15 and fitted<nominal and fitted<untrained,"held baseline gate")
    print(f"held_mae: untrained={untrained:.8f}, nominal={nominal:.8f}, trained={fitted:.8f}")
    print("FUTURE_FEATURE rejected; held training tuples disjoint")
    print("real CPU PyTorch training on fictional scalar recurrence; no hardware/GPU")

if __name__=="__main__":
    main()
