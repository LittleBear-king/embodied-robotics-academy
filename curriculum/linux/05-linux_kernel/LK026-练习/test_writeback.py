import unittest
from writeback import fixtures,replay

class WritebackTests(unittest.TestCase):
    def test_replies(self):
        expected = {
            "normal":[("cached",1,0,None,True),("cache-read",1,0,None,True),("submitted",1,0,1,True),("completed",1,1,None,False),("durability-out-of-model",1,1,None,False)],
            "edited_while_pending":[("cached",1,0,None,True),("submitted",1,0,1,True),("cached",2,0,1,True),("completed",2,1,None,True),("submitted",2,1,2,True),("completed",2,2,None,False)],
            "explicit_failure":[("cached",1,0,None,True),("submitted",1,0,1,True),("reported-failure",1,0,None,True),("submitted",1,0,1,True),("completed",1,1,None,False)],
            "receipt_missing":[("cached",1,0,None,True),("submitted",1,0,1,True)],
            "wrong_version":[("cached",1,0,None,True),("submitted",1,0,1,True),("unmatched-event",1,0,1,True),("completed",1,1,None,False)],
            "never_submitted":[("cached",1,0,None,True),("cache-read",1,0,None,True),("unmatched-event",1,0,None,True)],
        }
        cases=fixtures()
        self.assertEqual(set(cases),set(expected))
        for name, events in cases.items():
            with self.subTest(name=name):
                self.assertEqual(replay(events),expected[name])

    def test_no_implicit_state_across_runs(self):
        events=fixtures()["edited_while_pending"]
        self.assertEqual(replay(events),replay(events))
        self.assertEqual(replay([["read",None]]),[("cache-read",0,0,None,False)])
