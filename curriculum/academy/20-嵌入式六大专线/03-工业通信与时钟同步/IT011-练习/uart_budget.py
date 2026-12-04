from dataclasses import dataclass
from fractions import Fraction as F

US_PER_SECOND = 1_000_000


@dataclass(frozen=True)
class Format:
    width: int
    parity: str
    stops: int

    def __post_init__(self):
        if self.width not in (7, 8) or self.parity not in ('N', 'E', 'O') or self.stops not in (1, 2):
            raise ValueError('unsupported classroom format')

    @property
    def span(self):
        return 1 + self.width + (self.parity != 'N') + self.stops


def bit_us(baud):
    if baud <= 0:
        raise ValueError('nonpositive classroom baud')
    return F(US_PER_SECOND, baud)


def theoretical(baud, fmt):
    bit = bit_us(baud)
    cps = F(baud, fmt.span)
    return bit * fmt.span, cps, cps * fmt.width, F(fmt.width, fmt.span)


def frame_cells(value, fmt):
    if not 0 <= value < 1 << fmt.width:
        raise ValueError('payload not representable')
    bits = tuple((value >> i) & 1 for i in range(fmt.width))
    cells = (('start', 0),) + tuple(('data', v) for v in bits)
    if fmt.parity != 'N':
        cells += (('parity', sum(bits) % 2 ^ (fmt.parity == 'O')),)
    return cells + (('stop', 1),) * fmt.stops


def timeline(baud, fmt, values, extra_gap_us=0):
    q = bit_us(baud)
    gap = F(extra_gap_us)
    if gap < 0:
        raise ValueError('negative idle')
    now = F(0)
    out = []
    for i, item in enumerate(values):
        if i and gap:
            out.append(('idle', 1, now, now + gap))
            now += gap
        for category, level in frame_cells(item, fmt):
            out.append((category, level, now, now + q))
            now += q
    return out


def packet_window(baud, fmt, payload, management, count, between=0,
                  inside=0, lead=0, tail=0):
    if fmt.width != 8 or min(payload, management, between, inside, lead, tail) < 0:
        raise ValueError('invalid byte-packet budget')
    total_chars = payload + management
    if total_chars == 0 or count <= 0:
        raise ValueError('empty packet or window')
    on_wire = count * total_chars * fmt.span * bit_us(baud)
    idle_inside = count * (total_chars - 1) * F(inside)
    idle_between = (count - 1) * F(between)
    duration = on_wire + idle_inside + idle_between + F(lead) + F(tail)
    return on_wire, idle_inside, idle_between, duration, F(count * payload * US_PER_SECOND, duration)


def minimum_baud(required_bytes_sec, fmt, payload, management, between, inside=0):
    if fmt.width != 8 or payload <= 0 or min(required_bytes_sec, management, between, inside) < 0:
        raise ValueError('invalid capacity demand')
    if not required_bytes_sec:
        return F(0)
    total_chars = payload + management
    available = F(payload * US_PER_SECOND, required_bytes_sec) - between - (total_chars - 1) * inside
    return F(total_chars * fmt.span * US_PER_SECOND, available) if available > 0 else None


def full_characters_from_start(baud, fmt, window_us):
    if window_us < 0:
        raise ValueError('negative window')
    return F(window_us) // (bit_us(baud) * fmt.span)


def run():
    n = 0
    n81, e81, o81, n82, e82, e71 = (Format(*items) for items in
        ((8, 'N', 1), (8, 'E', 1), (8, 'O', 1), (8, 'N', 2), (8, 'E', 2), (7, 'E', 1)))

    def check(label, actual, expected):
        nonlocal n
        if actual != expected:
            raise AssertionError((label, actual, expected))
        print(f'{label}: {actual}')
        n += 1

    def rejects(label, callback, expected):
        try:
            callback()
        except ValueError as error:
            check(label, str(error), expected)
        else:
            raise AssertionError((label, 'not rejected'))

    check('9600 bit microseconds', bit_us(9600), F(625, 6))
    check('115200 bit microseconds', bit_us(115200), F(625, 72))
    check('9600 8N1', theoretical(9600, n81), (F(3125, 3), 960, 7680, F(4, 5)))
    check('115200 8N1', theoretical(115200, n81), (F(3125, 36), 11520, 92160, F(4, 5)))
    check('115200 8E1', theoretical(115200, e81), (F(6875, 72), F(115200, 11), F(921600, 11), F(8, 11)))
    check('115200 8N2', theoretical(115200, n82), (F(6875, 72), F(115200, 11), F(921600, 11), F(8, 11)))
    check('115200 8E2', theoretical(115200, e82), (F(625, 6), 9600, 76800, F(2, 3)))
    check('115200 7E1', theoretical(115200, e71), (F(3125, 36), 11520, 80640, F(7, 10)))
    check('nonsymmetric data least significant first', frame_cells(0x96, n81),
          (('start', 0), ('data', 0), ('data', 1), ('data', 1), ('data', 0),
           ('data', 1), ('data', 0), ('data', 0), ('data', 1), ('stop', 1)))
    check('three ones, even parity', frame_cells(7, e81)[-2:], (('parity', 1), ('stop', 1)))
    check('three ones, odd parity', frame_cells(7, o81)[-2:], (('parity', 0), ('stop', 1)))
    check('two stop slots instead of parity', frame_cells(7, n82)[-2:], (('stop', 1), ('stop', 1)))

    intervals = timeline(115200, n81, (0x96, 0x07), 50)
    check('high levels distinct at frame tail', tuple(x[:2] for x in intervals[8:11]),
          (('data', 1), ('stop', 1), ('idle', 1)))
    check('explicit gap boundaries', intervals[10], ('idle', 1, F(3125, 36), F(4925, 36)))
    check('two frames plus 50 microseconds', intervals[-1][-1], F(4025, 18))
    check('two characters without added gap', timeline(115200, n81, (0x96, 0x07))[-1][-1], F(3125, 18))
    check('finite two-character observation leading and trailing idle',
          packet_window(115200, n81, 2, 0, 1, lead=50, tail=50)[3], F(4925, 18))

    check('no-idle per-packet net payload', packet_window(115200, n81, 12, 4, 1)[-1], 8640)
    check('one repeating period includes post-packet gap',
          packet_window(115200, n81, 12, 4, 1, tail=2000),
          (F(12500, 9), 0, 0, F(30500, 9), F(216000, 61)))
    check('finite two-packet window excludes post-packet gap',
          packet_window(115200, n81, 12, 4, 2, between=2000),
          (F(25000, 9), 0, 2000, F(43000, 9), F(216000, 43)))
    check('two full periods restore average',
          packet_window(115200, n81, 12, 4, 2, between=2000, tail=2000)[-1], F(216000, 61))
    check('one packet has fifteen inside gaps',
          packet_window(115200, n81, 12, 4, 1, inside=25, tail=2000)[1:4],
          (375, 0, F(33875, 9)))
    check('no completed 9600 character in first millisecond', full_characters_from_start(9600, n81, 1000), 0)
    check('one complete at inclusive ending', full_characters_from_start(9600, n81, F(3125, 3)), 1)
    check('long-term fractional rate versus completed per fixed second',
          full_characters_from_start(115200, e81, US_PER_SECOND), 10472)
    check('minimum baud without management or idle', minimum_baud(12000, n81, 1, 0, 0), 120000)
    check('minimum baud with management and no idle', minimum_baud(12000, n81, 12, 4, 0), 160000)
    check('minimum baud at 3000 payload bytes/s', minimum_baud(3000, n81, 12, 4, 2000), 80000)
    check('inside idle tightens minimum', minimum_baud(3000, n81, 12, 4, 2000, 25), F(1280000, 13))
    check('fixed gaps alone exceed deadline', minimum_baud(12000, n81, 12, 4, 2000), None)
    check('zero transmit budget impossible', minimum_baud(3000, n81, 12, 4, 4000), None)
    check('zero demand', minimum_baud(0, n81, 12, 4, 2000), 0)

    rejects('invalid baud', lambda: bit_us(0), 'nonpositive classroom baud')
    rejects('invalid parity', lambda: Format(8, 'X', 1), 'unsupported classroom format')
    rejects('invalid stops', lambda: Format(8, 'N', 0), 'unsupported classroom format')
    rejects('outside seven bit range', lambda: frame_cells(128, e71), 'payload not representable')
    rejects('negative gap', lambda: timeline(115200, n81, (1, 2), -1), 'negative idle')
    rejects('negative payload', lambda: packet_window(115200, n81, -1, 4, 1), 'invalid byte-packet budget')
    rejects('seven bit char not an octet', lambda: packet_window(115200, e71, 1, 0, 1), 'invalid byte-packet budget')
    rejects('empty packet', lambda: packet_window(115200, n81, 0, 0, 1), 'empty packet or window')
    print(f'PASS: {n} deterministic cases')


if __name__ == '__main__':
    run()
