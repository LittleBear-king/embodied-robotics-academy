"""Resolve fake hexadecimal offsets against an exact synthetic build ID."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Row:
    build: str
    low: int
    high: int
    symbol: str

def resolve(rows, build, base, pc):
    if not re.fullmatch("[0-9a-f]{8}",build) or min(base,pc)<0:
        return "INVALID_INPUT"
    matching=[r for r in rows if r.build==build]
    if not matching: return "UNKNOWN_BUILD"
    if pc<base: return "BELOW_BASE"
    if any(r.low<0 or r.high<=r.low for r in matching): return "INVALID_ARCHIVE"
    hits=[r.symbol for r in matching if r.low<=pc-base<r.high]
    if len(hits)>1: return "AMBIGUOUS"
    return hits[0] if hits else "NO_SYMBOL"

if __name__=="__main__":
    bank=[Row("abc123ef",0x10,0x20,"read_encoder"),
          Row("abc123ef",0x20,0x30,"check_limits"),
          Row("def135ac",0x10,0x20,"reset_filter")]
    tests=[
      ("abc123ef",0x1000,0x1010,"read_encoder"),
      ("abc123ef",0x1000,0x1020,"check_limits"),
      ("abc123ef",0x1000,0x1030,"NO_SYMBOL"),
      ("def135ac",0x1000,0x1010,"reset_filter"),
      ("01234567",0x1000,0x1010,"UNKNOWN_BUILD"),
      ("abc123ef",0x1000,0x0fff,"BELOW_BASE"),
      ("ABC123ef",0x1000,0x1010,"INVALID_INPUT")]
    for build,base,pc,want in tests:
        got=resolve(bank,build,base,pc)
        assert got==want
        print(hex(pc),got)
    assert resolve(bank+[bank[0]],"abc123ef",0x1000,0x1010)=="AMBIGUOUS"
    assert resolve(bank+[Row("abc123ef",4,4,"x")],"abc123ef",0x1000,0x1010)=="INVALID_ARCHIVE"
