from fractions import Fraction as F

HEADER = bytes.fromhex('A6 01')


def decode(data, pressure_order='big'):
    if len(data) != 6:
        raise ValueError('length')
    if data[0] != HEADER[0]:
        raise ValueError('marker')
    if data[1] != HEADER[1]:
        raise ValueError('version')
    t = int.from_bytes(data[2:4], 'little', signed=True)
    p = int.from_bytes(data[4:6], pressure_order)
    return t, p, 20 + F(t, 4), F(3 * p, 20)


def code(value, zero, scale, minimum, maximum, field):
    if type(value) not in (int, F):
        raise ValueError(field + '_exact_input_required')
    result = (value - zero) / scale
    if result.denominator != 1:
        raise ValueError(field + '_off_grid')
    if not minimum <= result <= maximum:
        raise ValueError(field + '_raw_range')
    return result.numerator


def encode(temperature_c, pressure_kpa, pressure_order='big'):
    t = code(temperature_c, 20, F(1, 4), -32768, 32767, 'temperature')
    p = code(pressure_kpa, 0, F(3, 20), 0, 65535, 'pressure')
    return HEADER + t.to_bytes(2, 'little', signed=True) + p.to_bytes(2, pressure_order)


def policy(decoded):
    _, _, t, p = decoded
    result = []
    if not -40 <= t <= 125:
        result.append('temperature_outside_workcell')
    if not 0 <= p <= 1600:
        result.append('pressure_outside_workcell')
    return tuple(result)


def run():
    total = 0

    def check(label, actual, expected):
        nonlocal total
        if actual != expected:
            raise AssertionError((label, actual, expected))
        print(f'{label}: {actual}')
        total += 1

    def reject(label, call, expected):
        try:
            call()
        except ValueError as error:
            check(label, str(error), expected)
        else:
            raise AssertionError((label, 'not rejected', expected))

    forward = [
        ('zero', 'A6 01 00 00 00 00', (0, 0, F('20'), F('0'))),
        ('mixed order', 'A6 01 06 01 03 05', (262, 773, F('85.5'), F('115.95'))),
        ('negative raw, positive temperature', 'A6 01 ED FF 00 C7', (-19, 199, F('15.25'), F('29.85'))),
        ('min temperature, max pressure', 'A6 01 00 80 FF FF', (-32768, 65535, F('-8172'), F('9830.25'))),
        ('max temperature, pressure high bit', 'A6 01 FF 7F 80 00', (32767, 32768, F('8211.75'), F('4915.2'))),
        ('high pressure byte', 'A6 01 00 00 01 00', (0, 256, F('20'), F('38.4'))),
    ]
    for name, literal, expected in forward:
        check('decode ' + name, decode(bytes.fromhex(literal)), expected)

    reverse = [
        ('zero', 20, 0, 'A6 01 00 00 00 00'),
        ('mixed order', F('85.5'), F('115.95'), 'A6 01 06 01 03 05'),
        ('negative raw', F('15.25'), F('29.85'), 'A6 01 ED FF 00 C7'),
        ('closed lower temperature and largest policy pressure', -40, F('1599.9'), 'A6 01 10 FF 29 AA'),
        ('closed upper temperature', 125, 0, 'A6 01 A4 01 00 00'),
        ('minimum and maximum codes', -8172, F('9830.25'), 'A6 01 00 80 FF FF'),
        ('maximum signed code', F('8211.75'), 0, 'A6 01 FF 7F 00 00'),
    ]
    for name, t, p, literal in reverse:
        check('encode ' + name, encode(t, p).hex(' '), literal.lower())

    good = bytes.fromhex('A6 01 10 FF 29 AA')
    check('policy accepts closest lower pressure', policy(decode(good)), ())
    check('policy rejects adjacent low temperature', policy(decode(bytes.fromhex('A6 01 0F FF 00 00'))), ('temperature_outside_workcell',))
    check('policy rejects adjacent high pressure', policy(decode(bytes.fromhex('A6 01 00 00 29 AB'))), ('pressure_outside_workcell',))
    reject('short record', lambda: decode(good[:-1]), 'length')
    reject('trailing byte', lambda: decode(good + b'\x00'), 'length')
    reject('bad marker', lambda: decode(b'\x00' + good[1:]), 'marker')
    reject('unsupported version', lambda: decode(good[:1] + b'\x02' + good[2:]), 'version')
    reject('non-grid temperature', lambda: encode(F('23.1'), 0), 'temperature_off_grid')
    reject('halfway temperature', lambda: encode(F('20.125'), 0), 'temperature_off_grid')
    reject('pressure threshold off the grid', lambda: encode(20, 1600), 'pressure_off_grid')
    reject('unsigned negative raw', lambda: encode(20, F('-0.15')), 'pressure_raw_range')
    reject('signed raw upper overflow', lambda: encode(8212, 0), 'temperature_raw_range')
    reject('signed raw lower overflow', lambda: encode(F('-8172.25'), 0), 'temperature_raw_range')
    reject('unsigned raw overflow', lambda: encode(20, F('9830.4')), 'pressure_raw_range')
    reject('floating point not an exact input', lambda: encode(20.0, 0), 'temperature_exact_input_required')

    wrong = encode(F('85.5'), F('115.95'), pressure_order='little')
    check('wrong implementation passes its own roundtrip',
          decode(wrong, pressure_order='little')[2:], (F('85.5'), F('115.95')))
    check('but wrong bytes differ from golden', wrong.hex(' '), 'a6 01 06 01 05 03')
    check('wrong interpretation of golden remains plausible',
          decode(bytes.fromhex('A6 01 06 01 03 05'), pressure_order='little')[3], F('192.45'))

    checked_codes = 0
    for u in range(65536):
        low, high = u % 256, u // 256
        raw_record = bytes((166, 1, low, high, high, low))
        signed = u if u < 32768 else u - 65536
        t_c, p_kpa = F(80 + signed, 4), F(3 * u, 20)
        if decode(raw_record) != (signed, u, t_c, p_kpa) or encode(t_c, p_kpa) != raw_record:
            raise AssertionError((u, signed, t_c, p_kpa, raw_record))
        checked_codes += 1
    check('exhaustive per-field codes (paired patterns)', checked_codes, 65536)
    print(f'PASS: {total} deterministic cases')


if __name__ == '__main__':
    run()
