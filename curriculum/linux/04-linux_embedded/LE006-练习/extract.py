"""Decode the deliberately narrow AArch64 little-endian lesson format."""
import struct

def string(data):
    if not data.endswith(b'\0') or b'\0' in data[:-1] or len(data) < 2:
        raise ValueError('invalid string')
    try:
        return data[:-1].decode('ascii')
    except UnicodeDecodeError as exc:
        raise ValueError('not an ASCII fixture string') from exc


def extract(blob):
    def span(offset, size):
        if offset > len(blob) or size > len(blob) - offset:
            raise ValueError('out-of-file span')
        return blob[offset:offset + size]

    if span(0, 16)[:7] != b'\x7fELF\x02\x01\x01':
        raise ValueError('not a supported ELF identification')
    kind, machine, version, _, phoff, _, _, ehsize, entsize, count, *_ = struct.unpack(
        '<HHIQQQIHHHHHH', span(16, 48))
    if (kind, machine, version, ehsize, entsize) != (3, 183, 1, 64, 56) or not 1 <= count <= 4:
        raise ValueError('not a lesson header')

    loads, special = [], {}
    for a in range(count):
        t, _, off, addr, _, fsize, msize, _ = struct.unpack(
            '<IIQQQQQQ', span(phoff + a * entsize, entsize))
        contents = span(off, fsize)
        if t == 1:
            if fsize > msize:
                raise ValueError('invalid load segment')
            loads.append((off, addr, fsize))
        elif t in (2, 3):
            if t in special:
                raise ValueError('duplicate teaching segment')
            special[t] = contents

    interp = string(special[3]) if 3 in special else None
    if 2 not in special:
        return interp, ()
    raw = special[2]
    if len(raw) % 16:
        raise ValueError('partial dynamic entry')
    tags, needed = {}, []
    for tag, value in struct.iter_unpack('<qQ', raw):
        if tag == 0:
            break
        if tag == 1:
            needed.append(value)
        if tag in (5, 10):
            if tag in tags:
                raise ValueError('duplicate string table field')
            tags[tag] = value
    else:
        raise ValueError('missing dynamic terminator')

    if not needed:
        return interp, ()
    if tags.keys() != {5, 10} or not tags[10]:
        raise ValueError('incomplete string table description')
    addr, size = tags[5], tags[10]
    maps = [off + addr - base for off, base, filesz in loads
            if base <= addr and addr - base + size <= filesz]
    if len(maps) != 1:
        raise ValueError('no unique file-backed string table')
    table = span(maps[0], size)
    names = []
    for index in needed:
        stop = table.find(b'\0', index)
        if stop < 0:
            raise ValueError('needed string outside the table')
        names.append(string(table[index:stop + 1]))
    return interp, tuple(names)
