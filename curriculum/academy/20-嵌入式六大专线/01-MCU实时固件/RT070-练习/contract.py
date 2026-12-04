from fractions import Fraction
from struct import pack

def emit(t):
    if t is None:
        return bytes(3)
    if type(t) is not int:
        raise TypeError("integer or None")
    m, rem = divmod(abs(t), 2)
    if rem:
        m += m % 2
    q = -m if t < 0 else m
    c = min(120, max(-120, q))
    return bytes([1 if c == q else 2]) + c.to_bytes(2, 'big', signed=True)

def oracle(t):
    if t is None:
        return pack('>Bh', 0, 0)
    q = round(Fraction(t, 2))
    if -120 <= q <= 120:
        return pack('>Bh', 1, q)
    return pack('>Bh', 2, 120 if q > 120 else -120)

def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def report():
    groups = {
        'ordinary': [(-3,'01fffe'),(-1,'010000'),(0,'010000'),
                     (1,'010000'),(3,'010002'),(5,'010002')],
        'extreme': [(-32768,'02ff88'),(-242,'02ff88'),(-241,'01ff88'),
                    (241,'010078'),(242,'020078'),(32767,'020078')],
        'empty': [(None,'000000')],
    }
    for name, rows in groups.items():
        for t, expected in rows:
            require(emit(t).hex() == oracle(t).hex() == expected, (name,t))
        print(name, len(rows))
    for t in (False, True, 0.0, '', [], b''):
        try:
            emit(t)
        except TypeError:
            continue
        raise RuntimeError(('bad type', t))
    count = 0
    last = -120
    for t in range(-32768, 32768):
        result = emit(t)
        require(result == oracle(t), ('oracle',t))
        q = int.from_bytes(result[1:], 'big', signed=True)
        require(last <= q <= 120, ('nondecreasing',t))
        if t != -32768:
            mirror = emit(-t)
            require(mirror[0] == result[0] and q == -int.from_bytes(
                mirror[1:], 'big', signed=True), ('odd',t))
        last = q
        count += 1
    print('grid', count, 'invalid-type', 6)
    for t in (-242, -241, None, 0, 241, 242):
        print(t, emit(t).hex())

if __name__ == '__main__':
    report()
