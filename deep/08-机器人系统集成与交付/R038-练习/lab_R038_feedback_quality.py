"""Paper freshness windows, no real sensors, packets, writes or wall clock."""
from dataclasses import dataclass, replace
from math import isfinite
import unittest


@dataclass(frozen=True)
class Frame:
    acquisition_session: str
    delivery_session: str
    timebase: str
    sample_id: int
    sampled: int
    q: float
    valid: bool
    delivery_id: int


BASE=Frame("obs-A","relay-A","paper",15,10,.2,True,70)


class Monitor:
    def __init__(self):
        self.observation=None
        self.arrived=None
        self.delivery=None
        self.source="NO_OBSERVATION"
        self.gap=False
        self.last_eval=-1

    def time(self, now):
        if type(now) is not int or now < 0 or now < self.last_eval:
            raise ValueError("paper monotonic evaluation clock violated")
        self.last_eval=now

    def take(self,f,now):
        self.time(now)
        if (not isinstance(f,Frame)
            or (f.acquisition_session,f.delivery_session,f.timebase)
              != ("obs-A","relay-A","paper")):
            self.source="WRONG_SESSION_OR_CLOCK"
            return
        if type(f.delivery_id) is not int or f.delivery_id < 0:
            self.source="INVALID_DELIVERY_ID"
            return
        if self.delivery is not None and f.delivery_id<=self.delivery:
            self.source="DELIVERY_ID_NOT_FORWARD"
            return
        self.gap=self.delivery is not None and f.delivery_id>self.delivery+1
        self.delivery,self.arrived=f.delivery_id,now
        if (f.valid is not True or type(f.sample_id) is not int or f.sample_id < 0
            or type(f.sampled) is not int or not 0 <= f.sampled <= now
            or type(f.q) not in (int,float) or not isfinite(f.q)):
            self.source="INVALID_SAMPLE"
            return
        p=self.observation
        if p is not None and f.sample_id==p.sample_id:
            self.source=("SOURCE_REPEAT" if (f.sampled,f.q)==(p.sampled,p.q)
                         else "SAME_ID_CONFLICT")
            return
        if p is not None and (f.sample_id<p.sample_id or f.sampled<p.sampled):
            self.source="SAMPLE_NOT_FORWARD"
            return
        self.observation=f
        self.source="NEW_OBSERVATION"

    def snapshot(self,now):
        self.time(now)
        sample_age=None if self.observation is None else now-self.observation.sampled
        arrival_gap=None if self.arrived is None else now-self.arrived
        coverage=("NO_ARRIVAL" if arrival_gap is None else
                  "DELIVERY_SILENT" if arrival_gap>2 else
                  "DELIVERY_GAP_WITNESS" if self.gap else "DELIVERY_RECENT")
        quality=("NO_VALID_VALUE" if sample_age is None else
                 "OBSERVATION_STALE" if sample_age>3 else
                 "REVIEW_REQUIRED" if self.source!="NEW_OBSERVATION" or coverage!="DELIVERY_RECENT"
                 else "FRESH_SYNTHETIC")
        return coverage,self.source,quality,sample_age,arrival_gap


def ready():
    m=Monitor()
    m.take(BASE,10)
    return m


class Checks(unittest.TestCase):
    def test_freeze_has_recent_delivery_but_age_grows(self):
        m=ready()
        m.take(replace(BASE,delivery_id=71),12)
        self.assertEqual(m.snapshot(12),("DELIVERY_RECENT","SOURCE_REPEAT","REVIEW_REQUIRED",2,0))
        m.take(replace(BASE,delivery_id=72),14)
        self.assertEqual(m.snapshot(14),("DELIVERY_RECENT","SOURCE_REPEAT","OBSERVATION_STALE",4,0))

    def test_silence_is_distinct_from_freeze(self):
        m=ready()
        self.assertEqual(m.snapshot(13),("DELIVERY_SILENT","NEW_OBSERVATION","REVIEW_REQUIRED",3,3))
        self.assertEqual(m.snapshot(14),("DELIVERY_SILENT","NEW_OBSERVATION","OBSERVATION_STALE",4,4))

    def test_equal_values_can_be_new_measurement(self):
        m=ready()
        m.take(replace(BASE,sample_id=16,sampled=12,delivery_id=71),12)
        self.assertEqual(m.snapshot(12),("DELIVERY_RECENT","NEW_OBSERVATION","FRESH_SYNTHETIC",0,0))

    def test_delivered_recently_but_sample_is_already_old(self):
        m=Monitor()
        m.take(BASE,16)
        self.assertEqual(m.snapshot(16),("DELIVERY_RECENT","NEW_OBSERVATION","OBSERVATION_STALE",6,0))

    def test_wrong_session_and_clock_never_refresh_identity(self):
        for bad in (replace(BASE,acquisition_session="obs-B"),replace(BASE,timebase="wall"),
                    replace(BASE,delivery_session="relay-B")):
            m=ready()
            m.take(bad,12)
            self.assertEqual(m.snapshot(12),
                ("DELIVERY_RECENT","WRONG_SESSION_OR_CLOCK","REVIEW_REQUIRED",2,2))

    def test_gap_not_authorization_or_root_cause(self):
        m=ready()
        m.take(replace(BASE,sample_id=18,sampled=12,delivery_id=73),12)
        self.assertEqual(m.snapshot(12),
            ("DELIVERY_GAP_WITNESS","NEW_OBSERVATION","REVIEW_REQUIRED",0,0))

    def test_invalid_and_conflicting_sample_not_refresh(self):
        for p,reason in ((replace(BASE,delivery_id=71,q=float("nan")),"INVALID_SAMPLE"),
                         (replace(BASE,delivery_id=71,sampled=13),"INVALID_SAMPLE"),
                         (replace(BASE,delivery_id=71,q=.3),"SAME_ID_CONFLICT")):
            m=ready()
            m.take(p,12)
            self.assertEqual(m.snapshot(12),("DELIVERY_RECENT",reason,"REVIEW_REQUIRED",2,0))

    def test_delivery_replay_and_time_rollback(self):
        m=ready()
        m.take(replace(BASE,sample_id=16,sampled=12),12)
        self.assertEqual(m.snapshot(12),
             ("DELIVERY_RECENT","DELIVERY_ID_NOT_FORWARD","REVIEW_REQUIRED",2,2))
        with self.assertRaises(ValueError):
            m.snapshot(11)


if __name__ == "__main__":
    frozen=ready()
    frozen.take(replace(BASE,delivery_id=71),12)
    frozen.take(replace(BASE,delivery_id=72),14)
    print("SYNTHETIC FROZEN AT 14:",frozen.snapshot(14))
    print("SYNTHETIC DELIVERY OMITTED AT 14:",ready().snapshot(14))
    unittest.main(verbosity=2)
