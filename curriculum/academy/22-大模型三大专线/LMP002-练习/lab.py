"""Offline timeline model. Times are integer microseconds on a single simulated clock."""
import json


def measure(new_step=12000, role_at=4000, heartbeat=None, batch=1,
            token_bytes=(b'A', b'B', b'C'), decode_cost=1000,
            stop_after=None, fail_at=None, status_header=2000):
    if batch < 1 or new_step < 1 or decode_cost < 0 or role_at < 0:
        raise ValueError('invalid timeline')
    if heartbeat is not None and heartbeat < 0:
        raise ValueError('negative heartbeat')
    if status_header < 0 or (fail_at is not None and fail_at < 0):
        raise ValueError('negative event')
    if stop_after is not None and stop_after < 0:
        raise ValueError('negative generation limit')
    import codecs
    dec = codecs.getincrementaldecoder('utf-8')()
    events = [(status_header, 'http_header', ''), (role_at, 'role', '')]
    if heartbeat is not None:
        events.append((heartbeat, 'heartbeat', ''))
    pending = []
    pieces = token_bytes[:stop_after]
    for i, b in enumerate(pieces, 1):
        t = i * new_step
        events.append((t, 'token', str(i)))
        pending.append(b)
        if i % batch == 0 or i == len(pieces):
            events.append((t + decode_cost, 'content', b''.join(pending).hex()))
            pending.clear()
    first = {}
    trace = []
    def first_at(k, t):
        first.setdefault(k, t)
    for t, kind, data in sorted(events, key=lambda e:e[0]):
        if fail_at is not None and t >= fail_at:
            break
        trace.append([t,kind,data])
        if kind != 'token':
            first_at('wire', t)
        if kind in ('role','heartbeat','content'):
            first_at('body', t)
        if kind == 'token':
            first_at('token', t)
        if kind == 'content':
            first_at('content_frame', t)
            s = dec.decode(bytes.fromhex(data), final=False)
            if any(not c.isspace() for c in s):
                first_at('printable', t)
    return {'us':{k:first.get(k) for k in
                  ('wire','body','token','content_frame','printable')},'trace':trace}


def cases():
    return {'baseline':measure(),'late_role':measure(role_at=18000),
            'heartbeat':measure(heartbeat=3000,role_at=9000),
            'batch3':measure(batch=3),'empty':measure(stop_after=0),
            'cancel':measure(fail_at=12500),
            'utf8':measure(token_bytes=(b'\xe9',b'\xb8',b'\xad')),
            'space':measure(token_bytes=(b' ',b'x'))}


if __name__ == '__main__':
    print(json.dumps(cases(),indent=2,ensure_ascii=False))
