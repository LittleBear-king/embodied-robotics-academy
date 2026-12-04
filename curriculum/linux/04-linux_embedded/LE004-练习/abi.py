"""Read only a narrow, synthetic ARM ELF-header exercise format."""
import struct


def inspect(data):
    if len(data) < 16 or data[:4] != b'\x7fELF':
        raise ValueError('not an ELF identification block')
    cls, order, ident_version = data[4:7]
    if cls not in (1, 2) or order not in (1, 2) or ident_version != 1:
        raise ValueError('unsupported identification')
    size = 52 if cls == 1 else 64
    if len(data) != size:
        raise ValueError('fixture must contain exactly one header')
    prefix = '<' if order == 1 else '>'
    fmt = 'HHIIIIIHHHHHH' if cls == 1 else 'HHIQQQIHHHHHH'
    kind, machine, version, _, _, _, flags, ehsize, *_ = struct.unpack_from(prefix + fmt, data, 16)
    if version != 1 or ehsize != size or kind not in (1, 2, 3):
        raise ValueError('unsupported header')
    if (machine, cls) not in ((40, 1), (183, 2)):
        raise ValueError('not a machine/class pair covered in this exercise')
    pcs = 'unknown'
    if machine == 40 and kind in (2, 3) and flags >> 24 == 5:
        bits = flags & 0x600
        if bits == 0x600:
            raise ValueError('conflicting floating-point ABI declaration')
        pcs = {0x400: 'hard', 0x200: 'base', 0: 'unknown'}[bits]
    return dict(machine='ARM' if machine == 40 else 'AArch64', kind=kind,
                endian='LE' if order == 1 else 'BE', flags=flags,
                pcs=pcs, **{'class': 32 if cls == 1 else 64})


def compare(left, right):
    if any(left[k] != right[k] for k in ('machine', 'class', 'endian')):
        return 'format-mismatch'
    if {left['pcs'], right['pcs']} == {'hard', 'base'}:
        return 'pcs-mismatch'
    return 'header-match-only'
