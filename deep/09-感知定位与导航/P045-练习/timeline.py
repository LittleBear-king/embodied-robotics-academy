"""Pure synthetic causal replay. No network, clocks, files, or devices."""
from dataclasses import dataclass
from fractions import Fraction as F
import unittest

CLOCK={"wheel":(100,2),"imu":(1000,10),"map":(50,1)}
EPOCH={"A":0,"B":6}
FRAME={"wheel":"base","imu":"odom","map":"map"}
PERMIT={"wheel":2,"imu":3}
SHIFT={"A":(-10,5),"B":(-20,3)}


@dataclass(frozen=True)
class Packet:
    source: str
    epoch: str
    seq: int
    raw: int
    at: int
    frame: str
    value: tuple


@dataclass(frozen=True)
class Row:
    tick: int
    epoch: str
    before: tuple
    xy: tuple
    prediction: str
    events: tuple


def stamp(p):
    origin,interval=CLOCK[p.source]
    return EPOCH[p.epoch]+F(p.raw-origin,interval)


def pkt(source,ep,seq,t,at,value,frame=None):
    origin,interval=CLOCK[source]
    return Packet(source,ep,seq,origin+(t-EPOCH[ep])*interval,at,
                  frame or FRAME[source]+"-"+ep,value)


def fixture():
    A,B="A","B"
    boot=(
        pkt("wheel",A,0,0,0,(1,)), pkt("imu",A,0,0,0,(1,0)),
        pkt("wheel",A,1,1,1,(2,)), pkt("imu",A,1,2,2,(0,1)),
        pkt("map",A,0,3,3,(12,-4)),
        pkt("map",A,1,4,4,(12,-4),"map-other"),
        pkt("wheel",A,2,4,4,(1,)),
        pkt("map",A,2,4,5,(12,-4)),
        pkt("imu",A,2,5,6,(0,1)),
    )
    restart=(pkt("wheel",B,0,6,6,(1,)),
             pkt("imu",B,0,7,7,(1,0)),
             pkt("wheel",B,0,6,8,(1,)))
    return boot+restart


def replay(packets):
    xy=(0,0)
    hold={}
    seen=set()
    last={}
    rows=[]
    for t in range(10):
        ep="A" if t<6 else "B"
        ev=[]
        if t==6:
            xy=(0,0)
            hold.clear()
            last.clear()
            ev.append(("RESET",ep))
            prediction="RESET"
        elif t==0:
            prediction="INITIAL"
        else:
            unavailable=tuple(s for s in ("wheel","imu")
                              if s not in hold or t-hold[s][0]>PERMIT[s])
            if unavailable:
                prediction="HOLD_MISSING_OR_STALE:" + "+".join(unavailable)
            else:
                speed=hold["wheel"][1][0]
                direction=hold["imu"][1]
                xy=tuple(x+speed*y for x,y in zip(xy,direction))
                prediction="BOUNDED_PREDICT"
        before=xy
        arrivals=sorted((p for p in packets if p.at==t),
                        key=lambda p:(p.source,p.epoch,p.seq))
        for p in arrivals:
            key=(p.source,p.epoch,p.seq)
            if p.epoch!=ep:
                ev.append(("EPOCH_REJECT",key))
                continue
            if key in seen:
                ev.append(("DUPLICATE_REJECT",key))
                continue
            seen.add(key)
            tc=stamp(p)
            if tc.denominator!=1 or tc<EPOCH[ep] or tc>t:
                ev.append(("CLOCK_REJECT",key))
                continue
            if p.frame!=FRAME[p.source]+"-"+ep:
                ev.append(("FRAME_REJECT",key))
                continue
            if t-tc>(0 if p.source=="map" else 1):
                ev.append(("LATE_REJECT",key))
                continue
            if p.source in last and tc<=last[p.source]:
                ev.append(("REORDER_REJECT",key))
                continue
            last[p.source]=tc
            if p.source=="map":
                xy=tuple(x+y for x,y in zip(p.value,SHIFT[ep]))
                ev.append(("MAP_UPDATE",key))
            else:
                hold[p.source]=tc,p.value
                ev.append(("HOLD_INPUT",key))
        rows.append(Row(t,ep,before,xy,prediction,tuple(ev)))
    return tuple(rows)


class Audit(unittest.TestCase):
    def test_different_raw_values_share_causal_axis(self):
        w=pkt("wheel","A",8,2,2,(2,))
        i=pkt("imu","A",8,2,2,(1,0))
        m=pkt("map","A",8,2,2,(12,-4))
        self.assertEqual((w.raw,i.raw,m.raw),(104,1020,52))
        self.assertEqual(tuple(map(stamp,(w,i,m))),(2,2,2))
        self.assertEqual(stamp(pkt("wheel","A",0,0,0,(1,))),0)
        self.assertEqual(stamp(pkt("wheel","B",0,6,6,(1,))),6)

    def test_manual_trace_and_map_transform(self):
        rows=replay(fixture())
        self.assertEqual([r.xy for r in rows],
                         [(0,0),(1,0),(3,0),(2,1),(2,1),(2,2),(0,0),(0,0),(1,0),(1,0)])
        self.assertEqual(rows[3].before,(3,2))
        self.assertIn(("MAP_UPDATE",("map","A",0)),rows[3].events)

    def test_held_values_expire_and_reset_clears(self):
        rows=replay(fixture())
        self.assertEqual(rows[3].prediction,"BOUNDED_PREDICT")
        self.assertEqual(rows[4].prediction,"HOLD_MISSING_OR_STALE:wheel")
        self.assertEqual(rows[6].prediction,"RESET")
        self.assertEqual(rows[7].prediction,"HOLD_MISSING_OR_STALE:imu")
        self.assertEqual(rows[9].prediction,"HOLD_MISSING_OR_STALE:wheel")

    def test_reject_namespaces_late_and_duplicate(self):
        rows=replay(fixture())
        self.assertIn(("FRAME_REJECT",("map","A",1)),rows[4].events)
        self.assertIn(("LATE_REJECT",("map","A",2)),rows[5].events)
        self.assertIn(("EPOCH_REJECT",("imu","A",2)),rows[6].events)
        self.assertIn(("DUPLICATE_REJECT",("wheel","B",0)),rows[8].events)

    def test_clock_off_grid_and_causality_prefix(self):
        source=fixture()
        bad=Packet("wheel","A",9,101,1,"base-A",(50,))
        altered=replay(source+(bad,pkt("wheel","B",8,9,9,(20,))))
        self.assertIn(("CLOCK_REJECT",("wheel","A",9)),altered[1].events)
        self.assertEqual([r.xy for r in altered],[r.xy for r in replay(source)])
        self.assertEqual(replay(source)[:4],
                         replay(tuple(p for p in source if p.at<4))[:4])
        self.assertEqual(replay(source[::-1]),replay(source))

    def test_visible_older_held_input_does_not_overwrite_new(self):
        old=pkt("wheel","A",9,0,1,(99,))
        rows=replay(fixture()+(old,))
        self.assertIn(("REORDER_REJECT",("wheel","A",9)),rows[1].events)
        self.assertEqual(rows[2].xy,(3,0))


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        for row in replay(fixture()):
            print(row)
    else:
        unittest.main()
