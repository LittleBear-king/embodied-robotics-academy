from itertools import product

K = ("paper-adapter", 7, "channel-A", 4)
HOST = "host-7"
DEV = "adapter-7"
NAMES = {"usb_note": "USB_DELIVERY", "rx_note": "DRIVER_RX",
         "echo_note": "LOCAL_ECHO", "app_note": "USER_READ"}
# Synthetic additive map from adapter coordinate to host coordinate.
CORRECTION = (-3, -1)


def stamp(row):
    key, typ, source, clock, tick, extent = row
    if key != K or typ not in NAMES or extent != "complete" or tick is None:
        return "UNKNOWN", None
    label = NAMES[typ]
    supported = {("usb_note","completion",HOST), ("rx_note","software",HOST),
                 ("echo_note","software",HOST), ("app_note","read",HOST)}
    if (typ,source,clock) in supported:
        return label,(tick,tick)
    if (typ,source,clock)==("rx_note","hardware-mapped",DEV):
        return label,(tick+CORRECTION[0],tick+CORRECTION[1])
    return label,None


def check(a,b):
    left, x=stamp(a)
    right, y=stamp(b)
    if (left,right) != ("DRIVER_RX","USER_READ") or x is None or y is None:
        return "UNPROVEN",None
    diff=(y[0]-x[1],y[1]-x[0])
    return ("ORDERED" if diff[0]>=0 else "CONTRADICTION" if diff[1]<0 else "UNKNOWN_ORDER"),diff


def main():
    def f(typ="rx_note",source="hardware-mapped",clock=DEV,tick=15,extent="complete",key=K):
        return key,typ,source,clock,tick,extent
    app=f("app_note","read",HOST,20)
    examples=[
        (stamp(f()),("DRIVER_RX",(12,14))),
        (stamp(f("usb_note","completion",HOST,20)),("USB_DELIVERY",(20,20))),
        (stamp(f("echo_note","software",HOST,20)),("LOCAL_ECHO",(20,20))),
        (stamp(f("rx_note","software",HOST,20)),("DRIVER_RX",(20,20))),
        (stamp(f(clock="adapter-6")),("DRIVER_RX",None)),
        (stamp(f(source="hardware-raw")),("DRIVER_RX",None)),
        (stamp(f(tick=None)),("UNKNOWN",None)),
        (stamp(f(extent="prefix")),("UNKNOWN",None)),
        (stamp(f(key=("paper-adapter", 6, "channel-A", 4))),("UNKNOWN",None)),
        (stamp(f(typ="spoken")),("UNKNOWN",None)),
        (check(f(),app),("ORDERED",(6,8))),
        (check(f(tick=21),app),("ORDERED",(0,2))),
        (check(f(tick=22),app),("UNKNOWN_ORDER",(-1,1))),
        (check(f(tick=24),app),("CONTRADICTION",(-3,-1))),
        (check(f("echo_note","software",HOST,19),app),("UNPROVEN",None)),
        (check(f("usb_note","completion",HOST,19),app),("UNPROVEN",None)),
        (check(f(),f("app_note","read","host-6",20)),("UNPROVEN",None)),
        (check(f(),f("app_note","read",HOST,20,key=("paper-adapter",7,"channel-A",5))),
         ("UNPROVEN",None)),
    ]
    for i,(got,want) in enumerate(examples,1):
        if got!=want:
            raise AssertionError((i,got,want))

    grid=0
    for l,r,typ,src,clock,extent in product(range(10,27),range(12,25),NAMES,
                  ("hardware-mapped","software","completion","read","unknown"),
                  (DEV,HOST,"host-6"),("complete","prefix")):
        choices=set()
        if extent=="complete" and typ=="rx_note":
            if (src,clock)==("hardware-mapped",DEV):
                choices={r-(l+k) for k in (-3,-2,-1)}
            if (src,clock)==("software",HOST):
                choices={r-l}
        signs={v>=0 for v in choices}
        expect=("UNPROVEN",None) if not choices else (
            "ORDERED" if signs=={True} else "CONTRADICTION" if signs=={False} else "UNKNOWN_ORDER",
            (min(choices),max(choices)))
        got=check(f(typ,src,clock,l,extent),f("app_note","read",HOST,r))
        if got!=expect:
            raise AssertionError((l,r,typ,src,clock,extent,got,expect))
        grid+=1
    print("SYNTHETIC ONLY: USB-CAN provenance on paper; no hardware, frames or live clocks")
    print(f"PASS: {len(examples)} fixed cases; {grid} independent provenance contrasts")


if __name__=="__main__":
    main()
