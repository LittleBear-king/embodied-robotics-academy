"""Two-coordinate synthetic residual identifiability, no devices or diagnosis."""
from fractions import Fraction as F
import numpy as np

SHADOW = ((1, 1), (2, 2), (3, 3))
MIXED  = SHADOW + ((0, 1),)
DUPLICATE = SHADOW + ((4, 4),)
CASES = {
    "shadow_temp": (SHADOW, (2, 4, 6)),
    "shadow_gain": (SHADOW, (2, 4, 6)),
    "shadow_duplicate": (DUPLICATE, (2, 4, 6, 8)),
    "separated_temp": (MIXED, (2, 4, 6, 0)),
    "separated_gain": (MIXED, (2, 4, 6, 2)),
    "clean": (MIXED, (0, 0, 0, 0)),
    "mixed": (MIXED, (2, 4, 6, 1)),
    "wrong_model": (MIXED, (2, 4, 7, 1)),
}
EXPECTED = {
    "shadow_temp": (1, "ambiguous"),
    "shadow_gain": (1, "ambiguous"),
    "shadow_duplicate": (1, "ambiguous"),
    "separated_temp": (2, "temp_only"),
    "separated_gain": (2, "gain_only"),
    "clean": (2, "clean"),
    "mixed": (2, "mixed"),
    "wrong_model": (2, "model_mismatch"),
}

def check(cond, label):
    if not cond:
        raise RuntimeError(label)

def exact(A, y):
    col0, col1 = map(tuple, zip(*A, strict=True))
    d00 = sum(F(x)*x for x in col0)
    d01 = sum(F(x)*z for x,z in zip(col0,col1,strict=True))
    d11 = sum(F(z)*z for z in col1)
    b0 = sum(F(x)*v for x,v in zip(col0,y,strict=True))
    b1 = sum(F(z)*v for z,v in zip(col1,y,strict=True))
    det = d00*d11-d01*d01
    if det == 0:
        check(d00 > 0, "fixture rank")
        return 1, None, None
    pair = ((d11*b0-d01*b1)/det, (d00*b1-d01*b0)/det)
    residual = tuple(F(val)-x*pair[0]-z*pair[1] for (x,z),val in zip(A,y,strict=True))
    return 2, pair, residual

def verdict(rank, pair, residual):
    if rank < 2:
        return "ambiguous"
    if any(x != 0 for x in residual):
        return "model_mismatch"
    if pair == (0, 0):
        return "clean"
    if pair[0] == 0:
        return "gain_only"
    if pair[1] == 0:
        return "temp_only"
    return "mixed"

def main():
    for name,(A,y) in CASES.items():
        rank, pair, residual = exact(A,y)
        m = np.asarray(A,dtype=float)
        v = np.asarray(y,dtype=float)
        n_pair, _, n_rank, _ = np.linalg.lstsq(m,v,rcond=None)
        check(n_rank == rank, "numeric rank")
        if rank == 2:
            check(np.allclose(n_pair,np.array(pair,float),atol=1e-12,rtol=0), "numeric solution")
            check(np.allclose(v-m@n_pair,np.array(residual,float),atol=1e-12,rtol=0), "numeric residual")
        elif all(x==z for x,z in A):
            check(np.allclose(m@np.array([2.,0.]),m@np.array([0.,2.]),atol=0,rtol=0), "identical predictions")
        result = verdict(rank,pair,residual)
        check((rank,result)==EXPECTED[name], name)
        shown = ",".join(map(str,pair)) if pair is not None else "-"
        error = max(map(abs,residual)) if residual is not None else "-"
        print(f"{name} rank={rank} verdict={result} fit={shown} max_abs_residual={error}")
    print("checks=shadow_null_space,independent_channel,duplicated_row,wrong_model_residual")

if __name__ == "__main__":
    main()
