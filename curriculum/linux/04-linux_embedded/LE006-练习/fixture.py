"""Construct inert ELF-shaped data with no machine code, not executables."""
import struct

BASE = 0x20000


def fixture(interp=b'/lab/ld-fixture.so\0', names=('libjoint.so.1', 'libclock.so.2'),
            bad_map=False, bad_needed=False, no_null=False):
    table = b'\0'
    offsets = []
    for name in names:
        offsets.append(len(table))
        table += name.encode('ascii') + b'\0'
    if bad_needed:
        offsets[0] = len(table)
    phsize = 56
    iph = interp or b''
    dyn_off = 64 + phsize * (3 if interp is not None else 2) + len(iph)
    str_off = dyn_off + 16 * (len(offsets) + 3)
    dyn = [(1, i) for i in offsets] + [
        (5, BASE + str_off + (4096 if bad_map else 0)), (10, len(table)),
        (1 if no_null else 0, 0)]
    dynamic = b''.join(struct.pack('<qQ', t, v) for t, v in dyn)
    size = str_off + len(table)
    header = b'\x7fELF\x02\x01\x01' + bytes(9) + struct.pack(
        '<HHIQQQIHHHHHH', 3, 183, 1, 0, 64, 0, 0, 64, phsize,
        3 if interp is not None else 2, 0, 0, 0)

    def segment(t, off, count):
        return struct.pack('<IIQQQQQQ', t, 4, off, BASE + off, 0, count, count, 1)

    before = segment(3, dyn_off - len(iph), len(iph)) if interp is not None else b''
    return header + before + segment(1, 0, size) + segment(2, dyn_off, len(dynamic)) + iph + dynamic + table
