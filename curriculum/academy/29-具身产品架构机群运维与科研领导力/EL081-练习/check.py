from fractions import Fraction as F

A = {"single": F(8, 10), "joint": F(3, 10)}
B = {"single": F(6, 10), "joint": F(6, 10)}

def score(data, mix):
    if not 0 <= mix <= 1 or data.keys() != A.keys():
        raise ValueError("missing stratum or invalid mix")
    return mix * data["single"] + (1-mix) * data["joint"]

cases = [
    (F(0), F(3, 10), F(6, 10)),
    (F(1, 2), F(11, 20), F(6, 10)),
    (F(3, 5), F(6, 10), F(6, 10)),
    (F(4, 5), F(7, 10), F(6, 10)),
    (F(1), F(8, 10), F(6, 10)),
]
for mix, x, y in cases:
    actual = score(A, mix), score(B, mix)
    if actual != (x, y):
        raise RuntimeError((mix, actual, (x, y)))
    print(mix, *actual)
for data, mix in (({"single": F(4, 5)}, F(1, 2)), (A, F(11, 10))):
    try:
        score(data, mix)
    except ValueError:
        print("incomparable input rejected")
    else:
        raise RuntimeError("wrong input accepted")
if not score(A, F(9, 10)) > score(B, F(1, 2)):
    raise RuntimeError("separate mixes test")
print("unmatched headlines", score(A, F(9, 10)), score(B, F(1, 2)))
