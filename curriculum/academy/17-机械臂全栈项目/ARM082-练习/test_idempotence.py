from itertools import product
from unittest import TestCase
from paper_idempotence import Paper, replay_view, step

K = ('bench','order-1','stage-1')
J = ('bench','order-1','stage-2')
H = ('bench','order-2','stage-1')
W = ('bench-2','order-1','stage-1')
Y = 'blue'
# Independent one-key automaton: blank, reserved, orphan, moved, done.
RULES = {
 ('request','blank'):('reserved','reserved'),
 ('request','reserved'):('reserved','waiting'),
 ('request','orphan'):('orphan','waiting'),
 ('request','moved'):('moved','waiting'),
 ('request','done'):('done','historical_done'),
 ('effect','reserved'):('moved','paper_effect'),
 ('verify','moved'):('done','verified_done'),
 ('verify','done'):('done','historical_done'),
 ('reboot','reserved'):('orphan','reloaded'),
}

def reference(phase,event,color,proof):
    if event!='reboot' and phase!='blank' and color!=Y:
        return phase,'conflict'
    if event=='verify' and not proof and phase=='moved':
        return phase,'held'
    return RULES.get((event,phase),(phase,'reloaded' if event=='reboot' else 'held'))

class Idempotence(TestCase):
    def test_four_cut_points_and_indistinguishable_views(self):
        blank = Paper()
        reserved, _ = step(blank,'request',K,Y)
        moved, _ = step(reserved,'effect',K,Y)
        done, _ = step(moved,'verify',K,Y,True)
        boots = [step(row,'reboot')[0] for row in (blank,reserved,moved,done)]
        self.assertEqual([step(row,'request',K,Y)[1] for row in boots],
                         ['reserved','waiting','waiting','historical_done'])
        zero, one = boots[1:3]
        self.assertEqual(replay_view(zero),replay_view(one))
        self.assertEqual((len(zero.world),len(one.world)),(0,1))
        self.assertEqual(step(zero,'verify',K,Y,True)[1],'held')
        self.assertEqual(step(one,'verify',K,Y,True)[1],'verified_done')
        self.assertEqual(step(moved,'verify',K,Y,1)[1],'held')
        self.assertEqual(step(boots[3],'request',K,'yellow')[1],'conflict')

    def test_namespace_task_stage_and_paper_permit(self):
        s=Paper()
        for key in (K,J,H,W):
            s,result=step(s,'request',key,Y)
            self.assertEqual(result,'reserved')
            s,result=step(s,'effect',key,Y)
            self.assertEqual(result,'paper_effect')
            self.assertEqual(step(s,'effect',key,Y)[1],'held')
        self.assertEqual(len(s.world),4)
        self.assertEqual(step(s,'request',('','task','stage'),Y)[1],'invalid')
        self.assertEqual(step(s,'verify',J,'yellow',True)[1],'conflict')

    def test_independent_phase_table(self):
        alphabet=(('request',Y,False),('effect',Y,False),('verify',Y,True),
                  ('reboot',Y,False),('verify',Y,False),('request','yellow',False))
        n=0
        for seq in product(alphabet,repeat=5):
            s=Paper()
            phase='blank'
            fixed=None
            for event,color,proof in seq:
                if event=='request' and phase=='blank':
                    fixed=color
                # Reference local name translation for whichever color was first reserved.
                translated=Y if fixed is None or color==fixed else 'other'
                phase,expected=reference(phase,event,translated,proof)
                s,actual=step(s,event,K,color,proof)
                self.assertEqual(actual,expected)
                projection=(bool(s.ledger),bool(s.permits),len(s.world),
                            any(mark=='D' for _,_,mark in s.ledger))
                independent={
                    'blank':(False,False,0,False),
                    'reserved':(True,True,0,False),
                    'orphan':(True,False,0,False),
                    'moved':(True,False,1,False),
                    'done':(True,False,1,True),
                }
                self.assertEqual(projection,independent[phase])
            n+=1
        self.assertEqual(n,7776)
