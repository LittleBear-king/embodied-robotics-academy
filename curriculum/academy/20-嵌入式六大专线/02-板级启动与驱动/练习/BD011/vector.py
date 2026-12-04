"""Validate two words of a synthetic teaching image; never executes bytes."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Layout:
    ram_lo:int
    ram_end:int
    text_lo:int
    text_end:int
    stack_align:int=8
def inspect(data:bytes, off:int, layout:Layout):
    l=layout
    if off<0 or l.ram_lo>=l.ram_end or l.text_lo>=l.text_end or l.stack_align<=0:
        raise ValueError("invalid layout")
    if off+8>len(data): return None,{"truncated"}
    sp=int.from_bytes(data[off:off+4],'little')
    entry=int.from_bytes(data[off+4:off+8],'little')
    pc=entry&~1
    issues=set()
    if not l.ram_lo<sp<=l.ram_end: issues.add("stack-range")
    if sp%l.stack_align: issues.add("stack-alignment")
    if entry&1==0: issues.add("instruction-state")
    if not l.text_lo<=pc<l.text_end: issues.add("entry-range")
    return (sp,entry,pc),issues
def make(sp,entry): return sp.to_bytes(4,'little')+entry.to_bytes(4,'little')
if __name__=='__main__':
    print(inspect(make(0x20001000,0x08000101),0,Layout(0x20000000,0x20001000,0x08000100,0x08000400)))
