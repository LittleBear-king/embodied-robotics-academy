"""Synthetic package pin, logic and board net cross-check."""
from dataclasses import dataclass
from collections import defaultdict

@dataclass(frozen=True)
class Pin:
    package: str
    physical: str
    pad: str
    functions: tuple[str,...]
    kind: str = "signal"

def index(pins):
    by_pin, by_name = {}, defaultdict(list)
    for row in pins:
        key = row.package, row.physical
        if key in by_pin: raise ValueError(f"duplicate {key}")
        if not all((row.package, row.physical, row.pad)): raise ValueError("missing identity")
        if row.kind not in {'signal','power','ground','nc'}: raise ValueError("invalid kind")
        by_pin[key] = row
        for name in set((row.pad,*row.functions)):
            by_name[row.package,name].append(row.physical)
    return by_pin, {k:sorted(v) for k,v in by_name.items()}

def check(package, physical, advertised, indexes):
    by_pin, by_name=indexes
    row=by_pin.get((package,physical))
    if not row: return "no-pin"
    if row.kind != "signal": return "not-signal"
    if advertised not in (row.pad,*row.functions): return "mismatch"
    if len(by_name[package,advertised]) > 1: return "ambiguous-name"
    return "matches"

DEMO = [
    Pin('P48','12','PA2',('UART_TX',)), Pin('P48','13','PA3',('UART_TX',)),
    Pin('P48','14','VSS',(), 'ground'), Pin('P64','12','PB4',('UART_RX',)),
    Pin('P64','22','PA2',('UART_TX',)),
]
if __name__=='__main__':
    i=index(DEMO)
    for package,pin,name in [('P48','12','UART_TX'),('P48','14','UART_TX'),
                             ('P64','12','PA2'),('P64','22','UART_TX')]:
        print(package,pin,name,check(package,pin,name,i))
