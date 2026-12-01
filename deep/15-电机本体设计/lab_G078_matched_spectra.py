"""Synthetic spectra and cross-power only; no hardware, files or measurements."""
import cmath
from math import cos, isclose, pi, sin

N = 32
K = 6
MECH = (1, 1, -1, -1)
EMAG = (1j, -1j, 1j, -1j)


def at_bin(block, k):
    return 2 / len(block) * sum(
        sample * cmath.exp(-2j * pi * k * i / len(block))
        for i, sample in enumerate(block)
    )


def blocks(coeffs):
    return [
        [
            z.real * cos(2 * pi * K * i / N) - z.imag * sin(2 * pi * K * i / N)
            for i in range(N)
        ]
        for z in coeffs
    ]


def cross(left, right):
    return sum(x * y.conjugate() for x, y in zip(left, right, strict=True)) / len(left)


def stats(primary, reference):
    u, v = cross(primary, primary).real, cross(reference, reference).real
    c = cross(primary, reference)
    return u, v, c, None if not (u and v) else abs(c) ** 2 / (u * v)


def verify():
    eps = 1e-12
    audio = tuple(a + b for a, b in zip(MECH, EMAG, strict=True))
    # Two candidate models differ only in relative cross phase; not in any audio sample.
    models = (MECH, tuple(-v for v in EMAG))
    assert blocks(audio) == blocks(tuple(b + a for a, b in zip(MECH, EMAG, strict=True)))
    prior = [(2, 1, 1, 0.5), (2, 1, -1, 0.5)]  # Independent orthogonality arithmetic.
    for ref, expected in zip(models, prior, strict=True):
        observed = stats([at_bin(b, K) for b in blocks(audio)],
                         [at_bin(b, K) for b in blocks(ref)])
        assert all(abs(a - b) < eps for a, b in zip(observed, expected, strict=True))
        assert all(abs(at_bin(b, 5)) < eps for b in blocks(audio))
        print("audio power / ref power / complex cross / coherence:",
              observed[0], observed[1], complex(round(observed[2].real), round(observed[2].imag)),
              observed[3])

    # A rotated reference exposes a common conjugation mistake not visible in the real cases.
    quarter_turn = [at_bin(b, K) for b in blocks(tuple(1j * x for x in MECH))]
    recovered_audio = [at_bin(b, K) for b in blocks(audio)]
    assert abs(cross(recovered_audio, quarter_turn) + 1j) < eps

    # Averaging blockwise ratios would falsely give 1 across the board.
    for a, r in zip(audio, MECH, strict=True):
        assert isclose(stats((a,), (r,))[-1], 1)
    assert stats(audio, (0, 0, 0, 0))[-1] is None
    assert len(audio) == len(models[1]) == 4
    print("PASS: identical primary histories, independent cross-power sign, equal coherence, empty denominator")
    print("All inputs synthetic and dimensionless; no causal or device claims.")


if __name__ == "__main__":
    verify()
