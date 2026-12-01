"""Synthetic complex symmetry only; no actual rotor, assembly or measurement."""
from math import cos, pi, sin

N = 24
K = 3


def samples(z):
    return [z.real * cos(2 * pi * K * i / N) - z.imag * sin(2 * pi * K * i / N)
            for i in range(N)]


def regress(xs):
    # Independent orthogonal two-column regression on real time histories.
    return (sum(x * cos(2 * pi * K * i / N) for i, x in enumerate(xs))
            - 1j * sum(x * sin(2 * pi * K * i / N) for i, x in enumerate(xs))) * (2 / N)


def split(z0, z1, model_known=True):
    if not model_known or z0 is None or z1 is None:
        return None
    return (z0 + z1) / 2, (z0 - z1) / 2


def verify():
    u, v = 2 + 1j, 1 - 2j
    m0 = u + v
    assert samples(m0) == samples((u + v) + 0j) == samples(0j + (u + v))
    # Model sets the pair relation; it is not derived from the first view or tested hardware.
    scenarios = ((u, v), (u + v, 0j), (0j, u + v))
    for even, odd in scenarios:
        for basis in (1, -1, 1j, -1j):
            blocks = [samples(basis * even + basis * odd * s) for s in (1, -1)]
            before, after = [regress(block) for block in blocks]
            for block, value in zip(blocks, (before, after), strict=True):
                # With K=3 and N=24, indices 0 and 2 are exactly quarter-cycle apart.
                assert abs(complex(block[0], -block[2]) - value) < 1e-12
            found = split(before, after)
            assert all(abs(a - b) < 1e-12 for a, b in zip(found, (basis * even, basis * odd), strict=True))
            assert all(abs(abs(z) - abs(m0)) < 1e-12 for z in (before, after))

    assert split(m0, None) is None
    assert split(m0, m0, model_known=False) is None
    assert abs(m0) == abs(-m0)
    assert split(m0, m0) == (m0, 0j)
    assert split(m0, -m0) == (0j, m0)
    print("PASS: equal single view and magnitudes; phase-aligned even/odd splits and unsupported comparisons")
    print("Synthetic symmetry witness only, without real failure inference or operation.")


if __name__ == "__main__":
    verify()
