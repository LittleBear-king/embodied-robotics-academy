from itertools import product
from unittest import TestCase
from paper_owner import Card, State, decide

TRANSITIONS = {
 ('O','grant_teacher','supervisor'):'T',
 ('O','grant_auto','supervisor'):'A',
 ('T','release','supervisor'):'O',
 ('A','release','supervisor'):'O',
 ('F','reset','resetter'):'O',
}
ROLES = ('observer','teacher','auto','supervisor','resetter','stranger')
EVENTS = ('read','fault','candidate','grant_teacher','grant_auto','release','reset','bad')

def reference(s,c):
    old = s.mode
    k = (old,c.kind,c.role)
    current = type(c.epoch) is int and c.epoch == s.epoch
    proof = c.evidence is True
    w = TRANSITIONS.get(k) if current and proof else None
    if c.role == 'supervisor' and c.kind == 'fault' and old != 'F':
        w = 'F'
    if w is not None:
        return State(w,s.epoch+1),'changed'
    accepted = {
      (c.kind=='read' and c.role in ROLES[:-1]):'observed',
    }
    if (c.role,c.kind,old) == ('supervisor','fault','F'):
        return s,'already_latched'
    if current and (old,c.kind,c.role) in (('T','candidate','teacher'),('A','candidate','auto')):
        return s,'paper_admitted'
    return s,accepted.get(True,'denied')

class OwnerTest(TestCase):
    def test_recurrence_and_reset(self):
        s = State()
        history = (
          (Card('grant_teacher','supervisor',0,True),State('T',1),'changed'),
          (Card('candidate','auto',1),State('T',1),'denied'),
          (Card('candidate','teacher',1),State('T',1),'paper_admitted'),
          (Card('grant_auto','supervisor',1,True),State('T',1),'denied'),
          (Card('release','supervisor',1),State('T',1),'denied'),
          (Card('release','supervisor',1,True),State('O',2),'changed'),
          (Card('grant_teacher','supervisor',2,True),State('T',3),'changed'),
          (Card('candidate','teacher',1),State('T',3),'denied'),
          (Card('fault','supervisor',0),State('F',4),'changed'),
          (Card('fault','supervisor',0),State('F',4),'already_latched'),
          (Card('read','observer',0),State('F',4),'observed'),
          (Card('reset','resetter',3,True),State('F',4),'denied'),
          (Card('reset','resetter',4,True),State('O',5),'changed'),
          (Card('candidate','auto',5),State('O',5),'denied'),
          (Card('grant_auto','supervisor',5,True),State('A',6),'changed'),
          (Card('candidate','auto',6),State('A',6),'paper_admitted'),
        )
        for c,w,result in history:
            self.assertEqual(decide(s,c),(w,result))
            s=w

    def test_independent_matrix(self):
        n = 0
        for mode,kind,role,epoch,proof in product('OTAF',EVENTS,ROLES,(-1,True,1,2),(False,True,1)):
            s,c = State(mode,1),Card(kind,role,epoch,proof)
            self.assertEqual(decide(s,c),reference(s,c))
            n += 1
        self.assertEqual(n,2304)

    def test_bounded_event_orders(self):
        alphabet = (
           ('grant_teacher','supervisor','same',True),
           ('grant_auto','supervisor','same',True),
           ('release','supervisor','same',True),
           ('fault','supervisor','old',False),
           ('reset','resetter','same',True),
           ('candidate','teacher','same',False),
           ('candidate','auto','same',False),
           ('candidate','auto','old',False),
           ('candidate','observer','same',False),
           ('read','observer','old',False),
        )
        n = 0
        for seq in product(alphabet,repeat=4):
            s, r = State(), State()
            for kind,role,era,proof in seq:
                c = Card(kind,role,r.epoch if era == 'same' else r.epoch-1,proof)
                s,actual = decide(s,c)
                r,expected = reference(r,c)
                self.assertEqual((s,actual),(r,expected))
                accepted = [subject for subject in ROLES if
                            decide(s,Card('candidate',subject,s.epoch))[1]=='paper_admitted']
                self.assertEqual(len(accepted),int(s.mode in ('T','A')))
            n += 1
        self.assertEqual(n,10000)
