from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product


@dataclass(frozen=True)
class Budget:
    protected: int
    fixed_tail: int
    minimum_stuff: int
    maximum_stuff: int
    nominal_body: int
    upper_body: int
    spacing: int

    @property
    def charged(self):
        return self.nominal_body + self.spacing, self.upper_body + self.spacing


def abstract_upper(length):
    if type(length) is not int or length < 0:
        raise ValueError('length must be a nonnegative integer')
    return max(0, (length - 1) // 4)


def abstract_count(bits):
    """Only count for short synthetic strings, never serialize the output."""
    last, run, inserts = None, 0, 0
    for bit in bits:
        if bit not in ('0', '1'):
            raise ValueError('toy input is a binary string')
        if bit == last:
            run += 1
        else:
            last, run = bit, 1
        if run == 5:
            inserts += 1
            last, run = ('1' if bit == '0' else '0'), 1
    return inserts


def frame_budget(model, data_bytes, spacing=0):
    if model not in ('standard', 'extended') or type(data_bytes) is not int or not 0 <= data_bytes <= 8:
        raise ValueError('unsupported classroom data-frame summary')
    if type(spacing) is not int or spacing < 0:
        raise ValueError('negative or non-integer spacing')
    protected = 1 + (12 if model == 'standard' else 32) + 6 + 8 * data_bytes + 15
    fixed_tail = 1 + 2 + 7
    ceiling = abstract_upper(protected)
    nominal = protected + fixed_tail
    return Budget(protected, fixed_tail, 0, ceiling, nominal, nominal + ceiling, spacing)


def window(rows, spacing, include_tail):
    if type(spacing) is not int or spacing < 0:
        raise ValueError('negative or non-integer spacing')
    if any(row.spacing for row in rows):
        raise ValueError('pass uncharged frame bodies to prevent double spacing')
    intervals = len(rows) if include_tail else max(0, len(rows) - 1)
    return (sum(b.nominal_body for b in rows) + intervals * spacing,
            sum(b.upper_body for b in rows) + intervals * spacing)


def rate_ratio(work, capacity):
    a, b = work
    r, s = capacity
    if not 0 <= a <= b or not 0 < r <= s:
        raise ValueError('invalid demand or denominator')
    return F(a, s), F(b, r)


def verdict(ratio):
    lo, hi = ratio
    return 'covers_upper' if hi <= 1 else 'even_lower_fails' if lo > 1 else 'not_guaranteed'


def periodic_work(model, frames_per_second):
    if frames_per_second < 0:
        raise ValueError('negative offered rate')
    return tuple(frames_per_second * n for n in model.charged)


def goodput(charged, rate, bytes_per_frame):
    lo, hi = charged
    if lo <= 0 or rate <= 0 or bytes_per_frame < 0:
        raise ValueError('invalid ideal service input')
    return F(rate * bytes_per_frame, hi), F(rate * bytes_per_frame, lo)


def run():
    n = 0

    def check(label, got, expected):
        nonlocal n
        if got != expected:
            raise AssertionError((label, got, expected))
        print(f'{label}: {got}')
        n += 1

    check('short maxima and empty case', tuple(abstract_upper(i) for i in (0, 4, 5, 8, 9)), (0, 0, 1, 1, 2))
    check('altering toy source creates no inserted value', abstract_count('010101010'), 0)
    check('terminal five original equals one in this budget rule', abstract_count('00000'), 1)
    check('all same original may be below maximum', abstract_count('000000000'), 1)
    check('an insertion counts as start of future run', abstract_count('000001111'), 2)
    check('labels cutting a protected sequence do not imply reset',
          (abstract_count('00'), abstract_count('000'), abstract_count('00' + '000')), (0, 0, 1))

    explored = 0
    for size in range(13):
        outcomes = [abstract_count(''.join(bits)) for bits in product('01', repeat=size)]
        if max(outcomes) != abstract_upper(size) or min(outcomes) != 0:
            raise AssertionError((size, min(outcomes), max(outcomes)))
        explored += len(outcomes)
    check('exhaustive short abstract strings; not real frame fields', explored, 8191)

    std0 = frame_budget('standard', 0)
    std4 = frame_budget('standard', 4)
    ext0 = frame_budget('extended', 0)
    ext8 = frame_budget('extended', 8)
    std8 = frame_budget('standard', 8, 3)
    check('standard zero-byte frame budget without interval', std0, Budget(34, 10, 0, 8, 44, 52, 0))
    check('standard four-byte frame budget without interval', std4, Budget(66, 10, 0, 16, 76, 92, 0))
    check('extended zero-byte frame budget without interval', ext0, Budget(54, 10, 0, 13, 64, 77, 0))
    check('standard eight-byte protected segment and separately priced interval', std8,
          Budget(98, 10, 0, 24, 108, 132, 3))
    check('extended eight-byte independently computed body bound', ext8, Budget(118, 10, 0, 29, 128, 157, 0))
    check('extended price including spacing', frame_budget('extended', 8, 3).charged, (131, 160))
    check('standard price including spacing', std8.charged, (111, 135))
    check('paper duration at half a million bit-times per second',
          tuple(F(x * 1_000_000, 500000) for x in std8.charged), (222, 270))
    check('final spacing counted only if explicitly requested',
          (window((std4, std4, ext8), 3, True), window((std4, std4, ext8), 3, False)),
          ((289, 350), (286, 347)))
    check('conservative slack in fixed 500-bit window', 500 - window((std4, std4, ext8), 3, True)[1], 150)
    check('batch capacity with all spacing charged needs integral count',
          (500 // std8.charged[1], 500 // std8.charged[0]), (3, 4))

    for frequency, expected in (
        (3000, ((F(333, 500), F(81, 100)), 'covers_upper')),
        (4000, ((F(111, 125), F(27, 25)), 'not_guaranteed')),
        (5000, ((F(111, 100), F(27, 20)), 'even_lower_fails')),
    ):
        measured = rate_ratio(periodic_work(std8, frequency), (500000, 500000))
        check(f'paper load at {frequency} records/s', (measured, verdict(measured)), expected)
    check('equal upper boundary permitted by coursework',
          verdict(rate_ratio((80, 100), (100, 100))), 'covers_upper')
    check('lower at boundary does not disprove feasibility',
          verdict(rate_ratio((100, 105), (100, 100))), 'not_guaranteed')
    check('different assigned budget is a different denominator',
          verdict(rate_ratio(periodic_work(std8, 4000), (400000, 400000))), 'even_lower_fails')
    check('uncertain rate uses respective worst denominator endpoints',
          rate_ratio(periodic_work(std8, 4000), (480000, 520000)), (F(111, 130), F(9, 8)))
    check('ideal homogeneous data byte rate', goodput(std8.charged, 500000, 8), (F(800000, 27), F(4000000, 111)))
    check('useful six bytes is distinct from frame data rate',
          goodput(std8.charged, 500000, 6), (F(200000, 9), F(1000000, 37)))
    check('zero data bytes does not change bus price into zero bytes of work',
          (goodput(std0.charged, 500000, 0), std0.charged), ((0, 0), (44, 52)))

    for title, call in (
        ('input is not an abstract binary string', lambda: abstract_count('000102')),
        ('outside classroom length', lambda: frame_budget('standard', 9)),
        ('different protocol does not reuse classical budget', lambda: frame_budget('another-mode', 8)),
        ('invalid denominator refused', lambda: rate_ratio((100, 200), (0, 600))),
        ('do not double count spacing', lambda: window((std8,), 3, True)),
    ):
        try:
            call()
        except ValueError:
            check(title, 'rejected', 'rejected')
        else:
            raise AssertionError(title)
    print(f'PASS: {n} named deterministic checks, including {explored} short synthetic inputs')


if __name__ == '__main__':
    run()
