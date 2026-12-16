from fractions import Fraction as F
from itertools import product
import numpy as np

# x, v, d, u are authored scalar states/inputs, unit tick and grid length.
X=10
CASES=list(product((2,4),(0,1),(0,2)))
PAPER=(12,14,11,13,14,16,13,15)

def need(ok,why):
    if not ok: raise RuntimeError(why)

def mean(values):
    return sum(values,F(0))/len(values)

def floor(values):
    a=mean(values)
    return a,mean([(F(k)-a)**2 for k in values])

def main():
    q=np.asarray(CASES,dtype=np.int64)
    v,d,u=q.T
    observations=np.tile((np.arange(24)==X).astype(np.uint8),(len(q),1))
    need(np.unique(observations,axis=0).shape[0]==1,"same observation")
    xn=X+v+u-d
    np.testing.assert_array_equal(xn,PAPER)
    need(tuple(X+a+c-b for a,b,c in CASES)==PAPER,"paper labels")
    for verb in (0,2):
        bucket=[k for k,(_,_,w) in zip(PAPER,CASES,strict=True) if w==verb]
        avg,mse=floor(bucket)
        filtered=xn[u==verb]
        need(F(float(filtered.mean()))==avg and F(float(np.var(filtered)))==mse==F(5,4),"conditional variance")
        print("action",verb,"positions",bucket,"mean",avg,"min_image_action_MSE",mse)
    need(floor(PAPER)==(F(27,2),F(9,4)),"image only floor")
    print("one_identical_frame_for_8; min_image_only_MSE=9/4")
    print("known_v_surface_action=unique_exact_branch; not real dynamics or policy")

if __name__=="__main__":
    main()
