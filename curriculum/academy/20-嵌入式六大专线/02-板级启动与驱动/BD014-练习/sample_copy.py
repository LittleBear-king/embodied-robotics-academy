"""Make a paper byte picture; does not use pointers, images, or devices."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Markers:
    load_start: int
    run_start: int
    run_end: int

def picture(m, source, before):
    if (type(source) is not bytes or type(before) is not bytes
        or len(source)!=8 or len(before)!=8):
        raise ValueError("not the fixed paper inventory")
    if any(type(v) is not int for v in (m.load_start,m.run_start,m.run_end)):
        raise ValueError("coordinates must be paper integers")
    if not 40<=m.run_start<=m.run_end<=48:
        raise ValueError("outside the paper destination")
    n=m.run_end-m.run_start
    if not 10<=m.load_start<=18 or n>18-m.load_start:
        raise ValueError("outside the paper source")
    s=m.load_start-10
    a,b=m.run_start-40,m.run_end-40
    return before[:a]+source[s:s+n]+before[b:]
