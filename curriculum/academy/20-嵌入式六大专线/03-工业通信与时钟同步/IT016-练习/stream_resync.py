from dataclasses import dataclass

OPEN = ord('~')
CLOSE = ord('!')
MAX_BODY = 4


@dataclass(frozen=True)
class Event:
    category: str
    begin: int
    end: int
    detail: bytes | str


class SyntheticParser:
    """One input stream of the teaching format. No I/O."""
    def __init__(self):
        self.position = self.noise = self.peak = self.left = 0
        self.begin = None
        self.mode = 'seek'
        self.body = bytearray()
        self.closed = False

    def _clear(self):
        self.begin, self.mode, self.left = None, 'seek', 0
        self.body.clear()

    def _reject(self, end, reason):
        event = Event('reject', self.begin, end, reason)
        self._clear()
        return event

    def feed(self, data):
        if self.closed:
            raise ValueError('cannot append to ended fixture stream')
        if type(data) is not bytes:
            raise TypeError('fixture input must be bytes')
        events = []
        for byte in data:
            at = self.position
            self.position += 1
            if byte == OPEN:
                if self.mode != 'seek':
                    events.append(self._reject(at, 'interrupted_by_new_open'))
                self.begin, self.mode = at, 'length'
            elif self.mode == 'seek':
                self.noise += 1
            elif self.mode == 'length':
                if ord('0') <= byte <= ord('0') + MAX_BODY:
                    self.left = byte - ord('0')
                    self.mode = 'body' if self.left else 'tail'
                else:
                    events.append(self._reject(at + 1, 'illegal_length_symbol'))
            elif self.mode == 'body':
                if ord('A') <= byte <= ord('Z'):
                    self.body.append(byte)
                    self.peak = max(self.peak, len(self.body))
                    self.left -= 1
                    if not self.left:
                        self.mode = 'tail'
                else:
                    events.append(self._reject(at + 1, 'illegal_body_symbol'))
            elif self.mode == 'tail':
                if byte == CLOSE:
                    events.append(Event('record', self.begin, at + 1, bytes(self.body)))
                    self._clear()
                else:
                    events.append(self._reject(at + 1, 'missing_tail_marker'))
            else:
                raise AssertionError(self.mode)
        return tuple(events)

    def finish(self):
        if self.closed:
            return ()
        self.closed = True
        if self.mode == 'seek':
            return ()
        result = Event('truncated', self.begin, self.position, 'missing_' + self.mode)
        self._clear()
        return (result,)


def conserved(parser, events):
    emitted = 0
    previous_end = 0
    for item in events:
        if not previous_end <= item.begin < item.end <= parser.position:
            return False
        emitted += item.end - item.begin
        previous_end = item.end
    pending = 0
    if parser.begin is not None:
        if not previous_end <= parser.begin < parser.position:
            return False
        pending = parser.position - parser.begin
    return emitted + pending + parser.noise == parser.position


def replay(parts):
    parser = SyntheticParser()
    events = []
    for part in parts:
        events.extend(parser.feed(part))
        if not conserved(parser, events):
            raise AssertionError('prefix byte accounting')
    events.extend(parser.finish())
    if not conserved(parser, events) or parser.peak > MAX_BODY or parser.body:
        raise AssertionError('final byte accounting or candidate bound')
    return tuple(events), parser.noise, parser.peak


def partitions(data):
    for mask in range(1 << (len(data) - 1)):
        cuts = [0] + [i for i in range(1, len(data)) if mask & (1 << (i - 1))] + [len(data)]
        yield tuple(data[a:b] for a, b in zip(cuts, cuts[1:]))


def run():
    n = 0

    def check(label, observed, expected):
        nonlocal n
        if observed != expected:
            raise AssertionError((label, observed, expected))
        print(f'{label}: {observed}')
        n += 1

    baseline = b'?~2AB!~0!~9~1Z!'
    golden = (
        Event('record', 1, 6, b'AB'),
        Event('record', 6, 9, b''),
        Event('reject', 9, 11, 'illegal_length_symbol'),
        Event('record', 11, 15, b'Z'),
    )
    check('handwritten golden together including glued records', replay((baseline,)), (golden, 1, 2))
    check('body split and empty fragment ignored', replay((b'~2A', b'', b'B!')),
          ((Event('record', 0, 5, b'AB'),), 0, 2))
    check('only EOF declares missing body', replay((b'~2A', b'')),
          ((Event('truncated', 0, 3, 'missing_body'),), 0, 1))
    check('body complete yet missing tail', replay((b'~1X',)),
          ((Event('truncated', 0, 3, 'missing_tail'),), 0, 1))
    check('EOF after opening', replay((b'~',)),
          ((Event('truncated', 0, 1, 'missing_length'),), 0, 0))
    check('zero length still requires tail', replay((b'~0',)),
          ((Event('truncated', 0, 2, 'missing_tail'),), 0, 0))
    check('new opening during body survives', replay((b'~2A', b'~1B!')),
          ((Event('reject', 0, 3, 'interrupted_by_new_open'), Event('record', 3, 7, b'B')), 0, 1))
    check('new opening when waiting for length', replay((b'~~0!',)),
          ((Event('reject', 0, 1, 'interrupted_by_new_open'), Event('record', 1, 4, b'')), 0, 0))
    check('new opening when waiting for tail', replay((b'~1X~0!',)),
          ((Event('reject', 0, 3, 'interrupted_by_new_open'), Event('record', 3, 6, b'')), 0, 1))
    check('too-early tail rejected and subsequent valid start restored', replay((b'~2A!~1Z!',)),
          ((Event('reject', 0, 4, 'illegal_body_symbol'), Event('record', 4, 8, b'Z')), 0, 1))
    check('extra body bytes cannot be treated as part of prior record', replay((b'~1AB!~0!',)),
          ((Event('reject', 0, 4, 'missing_tail_marker'), Event('record', 5, 8, b'')), 1, 1))
    check('two empty bodies are two records', replay((b'~0!~0!',)),
          ((Event('record', 0, 3, b''), Event('record', 3, 6, b'')), 0, 0))
    check('reject out-of-range length immediately, never add truncated', replay((b'~5',)),
          ((Event('reject', 0, 2, 'illegal_length_symbol'),), 0, 0))
    check('only the bounded candidate body is retained', replay((b'?' * 4096, b'~4WXYZ', b'!')),
          ((Event('record', 4096, 4103, b'WXYZ'),), 4096, 4))
    check('stream without any bytes', replay((b'', b'')), ((), 0, 0))

    p = SyntheticParser()
    check('nonfinal empty chunk leaves pending state', (p.feed(b'~1X'), p.feed(b''), p.mode), ((), (), 'tail'))
    check('explicit end emits one diagnostic', p.finish(), (Event('truncated', 0, 3, 'missing_tail'),))
    check('second end is idempotent', p.finish(), ())
    try:
        p.feed(b'!')
    except ValueError as exc:
        check('cannot append after deliberate end', str(exc), 'cannot append to ended fixture stream')
    else:
        raise AssertionError('expected closed stream')

    checked = 0
    for partition in partitions(baseline):
        result = replay(partition)
        if result != (golden, 1, 2):
            raise AssertionError((partition, result))
        checked += 1
    check('every ordinal partition of the 15-byte fixture', checked, 16384)
    with_empty = (b'',) + tuple(x for byte in baseline for x in (bytes([byte]), b''))
    check('all single-byte chunks with inserted empty chunks', replay(with_empty), (golden, 1, 2))
    print(f'PASS: {n} named checks, including {checked} deterministic partitions')


if __name__ == '__main__':
    run()
