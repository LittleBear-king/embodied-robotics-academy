"""Small ELF64-LE program-header reader for self-built fixtures, not a loader."""
from pathlib import Path
import struct

def inspect(data):
    def part(pos, size):
        if pos < 0 or size < 0 or pos > len(data) or size > len(data) - pos:
            raise ValueError('outside-file')
        return data[pos:pos+size]
    if part(0, 4) != b'\x7fELF':
        raise ValueError('not-ELF')
    if part(4,3) != bytes([2,1,1]):
        raise ValueError('outside-ELF64-LE-v1')
    t, machine, version, entry, phoff, _, _, ehsize, phsize, n, *_ = struct.unpack('<HHIQQQIHHHHHH',part(16,48))
    if ehsize != 64 or version != 1 or n == 65535:
        raise ValueError('unsupported-header')
    if n and phsize != 56:
        raise ValueError('unsupported-phdr-size')
    part(phoff,n*phsize)
    interp=None
    for i in range(n):
        ptype,_,offset,_,_,filesz,_,_=struct.unpack('<IIQQQQQQ',part(phoff+i*phsize,56))
        if ptype == 3:
            raw=part(offset,filesz)
            if interp is not None or len(raw)<2 or raw[-1]!=0 or 0 in raw[:-1]:
                raise ValueError('bad-interpreter-field')
            interp=raw[:-1].decode('ascii')
    return t,machine,interp
