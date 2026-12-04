"""Invented retention and wake model, not an MCU power-mode interface."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Cap:
    clocks:frozenset
    ram:frozenset
    peripherals:frozenset
    wakes:frozenset
TABLE={
 "active":Cap(frozenset({"fast","slow"}),frozenset({"all","retained"}),frozenset({"link","sensor"}),frozenset()),
 "shallow":Cap(frozenset({"slow"}),frozenset({"all","retained"}),frozenset({"link"}),frozenset({"tick","pin"})),
 "stop":Cap(frozenset({"slow"}),frozenset({"retained"}),frozenset(),frozenset({"tick","pin"})),
 "standby":Cap(frozenset(),frozenset(),frozenset(),frozenset({"pin"}))
}
def choose(mode,wake,ram,peripherals,clocks):
    if mode not in TABLE or mode=="active": return "UNKNOWN_SLEEP_MODE"
    c=TABLE[mode]
    if wake not in c.wakes:return "WAKE_UNAVAILABLE"
    if not set(ram)<=c.ram:return "RAM_NOT_RETAINED"
    if not set(peripherals)<=c.peripherals:return "PERIPHERAL_NOT_RETAINED"
    if not set(clocks)<=c.clocks:return "CLOCK_UNAVAILABLE"
    return "MODEL_ELIGIBLE"
if __name__=="__main__":
    tests=[
       ("shallow","tick",["all"],["link"],["slow"],"MODEL_ELIGIBLE"),
       ("stop","tick",["retained"],[],["slow"],"MODEL_ELIGIBLE"),
       ("standby","pin",[],[],[],"MODEL_ELIGIBLE"),
       ("stop","tick",["all"],[],[],"RAM_NOT_RETAINED"),
       ("stop","pin",[],["link"],[],"PERIPHERAL_NOT_RETAINED"),
       ("standby","tick",[],[],[],"WAKE_UNAVAILABLE"),
       ("shallow","pin",[],[],["fast"],"CLOCK_UNAVAILABLE"),
       ("unlisted","pin",[],[],[],"UNKNOWN_SLEEP_MODE")]
    for m,w,r,p,c,want in tests:
        assert choose(m,w,r,p,c)==want
        print(m,w,want)
