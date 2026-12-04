from fractions import Fraction as F
from itertools import combinations,permutations,product
import unittest
from audit import (choose_frame,closed_loop,demo,legacy_render_driven,physics_wall_marks,
                   queue_completions,simulate)


class Verify(unittest.TestCase):
    def test_action_prefix_oracle_and_render_subsets(self):
        schedules=[p for k in range(5) for p in combinations(range(4),k)]
        count=0
        for u in product((-2,0,3),repeat=3):
            expected=[(i,F(sum(u[:i]))) for i in range(4)]
            for p in schedules:
                trace,frames=simulate(u,p)
                self.assertEqual(trace,expected)
                self.assertEqual(frames,[(i,int(expected[i][1]//2)) for i in p])
                count+=1
        self.assertEqual(count,432)

    def test_aliasing_and_wrong_timing(self):
        r=demo()
        self.assertTrue(r["pure_trace_same"])
        self.assertEqual(r["pure_terminal"],["6","6"])
        self.assertEqual(r["wrong_callback_terminal"],[["4","4"],["3","3"]])
        self.assertEqual(r["same_pixel_different_status"],[[2,False],[2,True]])
        self.assertEqual(r["sampled_frame_ticks"],[[0,2,6],[1,3,5]])

    def test_capture_gate_is_not_arrival_order(self):
        rows=[(7,0,1,"old"),(7,3,4,"valid"),(7,4,7,"not_ready"),
              (7,6,6,"future"),(6,5,5,"wrong_episode")]
        for r in permutations(rows):
            self.assertEqual(choose_frame(r,7,5,6,2),(3,"valid"))
            self.assertIsNone(choose_frame(r,7,5,6,1))
            self.assertEqual(choose_frame(r,7,5,7,1),(4,"not_ready"))

    def test_fifo_closed_form_max_plus(self):
        count=0
        for gaps in product((0,1,3),repeat=3):
            a=[0]
            for g in gaps:
                a.append(a[-1]+g)
            for s in (F(1,2),F(3,2),F(5,2)):
                expected=[max(F(a[i])+(j+1-i)*s for i in range(j+1)) for j in range(len(a))]
                self.assertEqual(queue_completions(a,s),expected)
                count+=1
        self.assertEqual(count,81)
        self.assertEqual(demo()["async_FIFO_finish_each_frame"],["5/2","5","15/2","10"])

    def test_serial_wall_marks_are_accounting_only(self):
        a=physics_wall_marks(6,2)
        b=physics_wall_marks(6,2,5,2)
        self.assertEqual(a,[2,4,6,8,10,12])
        self.assertEqual(b,[2,9,11,18,20,27])
        self.assertEqual(demo()["completed_by_wall_14_within_6_step_job"],[6,3])
        self.assertEqual(demo()["physical_commit_ms_with_blocking_render"],["2","4","11","13","20","22"])
        self.assertEqual(demo()["physical_commits_by_wall_14_with_blocking_render"],4)

    def test_camera_feedback_is_part_of_the_protocol(self):
        self.assertEqual(closed_loop(0,3),[0,1,0,1])
        self.assertEqual(closed_loop(1,3),[0,1,2,1])
        self.assertEqual(demo()["pixel_feedback_fresh_vs_delayed"],[[0,1,0,1],[0,1,2,1]])

    def test_fail_closed(self):
        for fn,args in ((simulate,([1],(-1,))),
                        (choose_frame,([(1,4,3,"bad")],1,5,5,2)),
                        (choose_frame,([(1,1,1,"x"),(1,1,2,"y")],1,2,2,1)),
                        (legacy_render_driven,([1],(0,1))),
                        (queue_completions,((2,1),1)),
                        (physics_wall_marks,(1,0))):
            with self.assertRaises(ValueError):
                fn(*args)


if __name__=="__main__":
    unittest.main()
