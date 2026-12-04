import itertools
import unittest
from model import load, replay


class PreemptPaperTests(unittest.TestCase):
    def test_modes(self):
        d=load()
        matches=[replay(d["window"],d["events"]+bounds) for bounds in d["modes"].values()]
        self.assertEqual(matches,[
            ("known",{"switches":[[2,3,1]],"blocked":[],"pending_since":None,"end_depth":0}),
            ("known",{"switches":[[2,7,5]],"blocked":[[3,2],[5,1]],"pending_since":None,"end_depth":0}),
        ])

    def test_interval_oracle(self):
        intervals=[(lo,hi) for lo in range(5) for hi in range(lo+1,6)]
        for spans, requested, mask in itertools.product(itertools.combinations_with_replacement(intervals,2),range(6),range(64)):
            points=[i for i in range(6) if mask&(1<<i) and i>=requested]
            available=[t for t in points if not any(lo<=t<hi for lo,hi in spans)]
            picked=available[0] if available else None
            blocked=[[t,sum(lo<=t<hi for lo,hi in spans)] for t in points if picked is None or t<picked]
            events=[[i,"point"] for i in range(6) if mask&(1<<i)]+[[requested,"want"]]
            events += [r for lo,hi in spans for r in ([lo,"enter"],[hi,"exit"])]
            expected={"switches":[] if picked is None else [[requested,picked,picked-requested]],"blocked":blocked,
                      "pending_since":requested if picked is None else None,"end_depth":0}
            self.assertEqual(replay(6,events),("known",expected))

    def test_negatives(self):
        self.assertEqual(replay(5,[],False),("unknown",None))
        self.assertEqual(replay(5,[[1,"exit"]]),("underflow",None))
        self.assertEqual(replay(5,[[5,"point"]]),("scope",None))
        self.assertEqual(replay(5,[[2,"want"],[1,"want"],[2,"point"]])[1]["switches"],[[1,2,1]])
        self.assertEqual(replay(5,[[1,"enter"],[2,"want"],[3,"exit"]])[1]["pending_since"],2)
