from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Context:
    station: int = 11
    ticket: int | None = 31
    session: int = 4
    now: int = 12
    max_age: int = 4
    source_confirmed: bool = True
    role_allowed: bool = True
    review_open: bool = True
    seen: frozenset = frozenset()


def checksum_matches(frame):
    return len(frame) == 8 and sum(frame[:7]) % 256 == frame[7]


def assess(frame, context):
    if len(frame) != 8:
        return 'not_checked', 'length'
    marker, version, station, ticket, choice, session, created, _ = frame
    if marker != 0xD7:
        return 'not_checked', 'marker'
    if version != 1:
        return 'not_checked', 'version'
    if not checksum_matches(frame):
        return 'mismatch', 'checksum'

    if choice not in (1, 2):
        return 'matched', 'unknown_disposition'
    if not context.source_confirmed:
        return 'matched', 'unconfirmed_source'
    if not context.role_allowed:
        return 'matched', 'role_not_allowed'
    if context.ticket is None:
        return 'matched', 'unknown_context'
    if station != context.station:
        return 'matched', 'wrong_station'
    if ticket != context.ticket:
        return 'matched', 'wrong_ticket'
    if session != context.session:
        return 'matched', 'wrong_session'
    age = context.now - created
    if age < 0:
        return 'matched', 'future'
    if age > context.max_age:
        return 'matched', 'expired'
    identity = station, ticket, choice, session, created
    if identity in context.seen:
        return 'matched', 'already_seen'
    if not context.review_open:
        return 'matched', 'review_closed'
    return 'matched', 'eligible_for_human_review'


def run():
    # Hand-auditable local fixtures, not protocol frames.
    golden = bytes.fromhex('D7 01 0B 1F 02 04 08 10')
    wrong_station = bytes.fromhex('D7 01 0C 1F 02 04 08 11')
    wrong_ticket = bytes.fromhex('D7 01 0B 20 02 04 08 11')
    wrong_session = bytes.fromhex('D7 01 0B 1F 02 05 08 11')
    stale = bytes.fromhex('D7 01 0B 1F 02 04 01 09')
    future = bytes.fromhex('D7 01 0B 1F 02 04 0D 15')
    invalid_choice = bytes.fromhex('D7 01 0B 1F 09 04 08 17')
    unsupported = bytes.fromhex('D7 02 0B 1F 02 04 08 11')
    broken = bytes.fromhex('D7 01 0B 1F 02 05 08 10')
    cx = Context()
    seen = frozenset({(11, 31, 2, 4, 8)})
    checks = [
        ('golden sum', sum(golden[:-1]), 272),
        ('golden checksum', golden[-1], 16),
        ('golden only enters human review', assess(golden, cx), ('matched', 'eligible_for_human_review')),
        ('zero age permitted', assess(golden, replace(cx, now=8)), ('matched', 'eligible_for_human_review')),
        ('four ticks allowed, five denied', assess(golden, replace(cx, now=13)), ('matched', 'expired')),
        ('checksum fine, wrong station', assess(wrong_station, cx), ('matched', 'wrong_station')),
        ('checksum fine, wrong ticket', assess(wrong_ticket, cx), ('matched', 'wrong_ticket')),
        ('checksum fine, wrong session', assess(wrong_session, cx), ('matched', 'wrong_session')),
        ('checksum fine, stale', assess(stale, cx), ('matched', 'expired')),
        ('checksum fine, future', assess(future, cx), ('matched', 'future')),
        ('checksum fine, undefined disposition', assess(invalid_choice, cx), ('matched', 'unknown_disposition')),
        ('checksum fine, source unconfirmed', assess(golden, replace(cx, source_confirmed=False)), ('matched', 'unconfirmed_source')),
        ('checksum fine, role not allowed', assess(golden, replace(cx, role_allowed=False)), ('matched', 'role_not_allowed')),
        ('checksum fine, no trustworthy current task', assess(golden, replace(cx, ticket=None)), ('matched', 'unknown_context')),
        ('checksum fine, duplicate evidence', assess(golden, replace(cx, seen=seen)), ('matched', 'already_seen')),
        ('checksum fine, review closed', assess(golden, replace(cx, review_open=False)), ('matched', 'review_closed')),
        ('immutable outside context stays unchanged', cx.seen, frozenset()),
        ('truncated', assess(golden[:-1], cx), ('not_checked', 'length')),
        ('extra byte', assess(golden + b'\x00', cx), ('not_checked', 'length')),
        ('unknown marker', assess(b'\x00' + golden[1:], cx), ('not_checked', 'marker')),
        ('unknown version is not evaluated by current parser', assess(unsupported, cx), ('not_checked', 'version')),
        ('yet current arithmetic happens to match unknown version', checksum_matches(unsupported), True),
        ('accidental single bit damage', assess(broken, cx), ('mismatch', 'checksum')),
    ]
    for label, actual, expected in checks:
        if actual != expected:
            raise AssertionError((label, actual, expected))
        print(f'{label}: {actual}')
    n = 0
    for slot in range(len(golden)):
        for bit in range(8):
            copy = bytearray(golden)
            copy[slot] ^= 1 << bit
            if checksum_matches(copy):
                raise AssertionError((slot, bit))
            n += 1
    if n != 64:
        raise AssertionError(n)
    print(f'PASS: {len(checks)} boundary cases and {n} accidental single-bit checks')


if __name__ == '__main__':
    run()
