"""Paper ADC measurement model. No device, configuration or sampling actions."""
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Record:
    code: int
    window_qualified: bool = True
    session: str = "paper"


def validate(row):
    if row.session != "paper" or not row.window_qualified:
        raise ValueError("unqualified paper window or session")
    if type(row.code) is not int or not 0 < row.code < 4095:
        raise ValueError("out of model or possibly clipped code")


def calibrate(low, high, reference_amp):
    for row in (low, high):
        validate(row)
    if not isinstance(reference_amp, F) or reference_amp <= 0:
        raise ValueError("positive independent paper reference required")
    gain = (high.code - low.code) / (2 * reference_amp)
    if gain <= 0:
        raise ValueError("unexpected gain for the declared sign")
    return F(high.code + low.code, 2), gain


def estimate(row, bias, gain, *, bias_half=F(0), gain_half=F(0), code_half=F(1, 2)):
    validate(row)
    if not (gain > gain_half >= 0 and bias_half >= 0 and code_half >= 0):
        raise ValueError("invalid or nonpositive gain interval")
    centered = row.code - bias
    intervals = [(centered + e) / g
                 for e in (-(bias_half + code_half), bias_half + code_half)
                 for g in (gain - gain_half, gain + gain_half)]
    return centered / gain, (min(intervals), max(intervals))


if __name__ == "__main__":
    offset, gain = calibrate(Record(1848), Record(2248), F(2))
    print("SYNTHETIC ONLY:", offset, gain)
    for code in (2173, 1923):
        print(code, estimate(Record(code), offset, gain, bias_half=F(2), gain_half=F(2)))
