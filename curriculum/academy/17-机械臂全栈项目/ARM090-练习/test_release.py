from dataclasses import replace
from itertools import product
from unittest import TestCase
from paper_release import Contract, Interpreter, Record, Rehearsal, Review, assess, view

NEW=Interpreter('new-build-A',frozenset({'s1','s2'}),'kit1',True)
OLD=Interpreter('back-build-B',frozenset({'s1'}),'kit1',True)
C=Contract(NEW.artifact,OLD.artifact,'kit1')
KEY=('unit-a','hold','era-1')
PENDING=Record(KEY,KEY,'s1','kit1',(True,None,True),'pending')
FINISHED=Record(('unit-b','hold','era-1'),('unit-b','hold','era-1'),'s1','kit1',(True,True,True),'success')
R=Rehearsal(OLD.artifact,True,True)

class ReleaseTest(TestCase):
    def test_rehearsal_and_data(self):
        archive=(PENDING,FINISHED)
        self.assertEqual(assess(C,NEW,OLD,archive,archive,R),Review('paper_eligible',frozenset()))
        self.assertIn('changed_archive',assess(C,NEW,OLD,archive,(FINISHED,),R).issues)
        self.assertIn('rehearsal_unproved',assess(C,NEW,OLD,archive,archive,replace(R,no_execution=False)).issues)
        self.assertIn('rehearsal_unproved',assess(C,NEW,OLD,archive,archive,replace(R,restored_artifact='just-old')).issues)
        self.assertIn('wrong_artifacts',assess(C,NEW,replace(OLD,artifact='other'),archive,archive,R).issues)
        newer=(replace(PENDING,schema='s2'),FINISHED)
        self.assertIn('unreadable_archive',assess(C,NEW,OLD,newer,newer,R).issues)
        self.assertIn('unsound_candidate',assess(C,replace(NEW,conservative=False),OLD,archive,archive,R).issues)
        self.assertIn('unsound_fallback',assess(C,NEW,replace(OLD,conservative=False),archive,archive,R).issues)
        self.assertEqual(assess(C,NEW,OLD,(),(),R).issues,{'bad_archive'})
        self.assertIn('bad_archive',assess(C,NEW,OLD,(PENDING,PENDING),(PENDING,PENDING),R).issues)

    def test_truth_and_history_oracle(self):
        n=0
        for ev,key,s,c,policy in product(product((None,False,True),repeat=3),
                         (None,KEY,('unit-a','hold','era-2')),('s1','s2'),('kit1','kit2'),(False,True)):
            b=replace(OLD,conservative=policy)
            case=replace(PENDING,proved_key=key,schema=s,config=c,evidence=ev)
            names=('closed','present','retained')
            known_positive={k for k,v in zip(names,ev) if v is True}
            known_negative={k for k,v in zip(names,ev) if v is False}
            if (s,c)!=('s1','kit1'):
                wanted='unreadable'
            elif key!=KEY:
                wanted='pending'
            else:
                wanted='success' if (known_positive==set(names) if policy else not known_negative) else 'pending'
            self.assertEqual(view(b,case),wanted,case)
            stale=replace(case,schema='s1',config='kit1',printed='success')
            ok_history=key==KEY and known_positive==set(names)
            self.assertEqual('unproved_success_in_archive' not in assess(C,NEW,OLD,(stale,),(stale,),R).issues,ok_history)
            n+=1
        self.assertEqual(n,648)

    def test_independent_gate_cross_product(self):
        a=(PENDING,FINISHED)
        for stat,compat,preserve,safe,proof in product((False,True),repeat=5):
            archive=a if compat else (replace(PENDING,schema='s2'),FINISHED)
            if not stat:
                archive=(replace(archive[0],printed='success'),archive[1])
            restore=archive if preserve else archive[:-1]
            receipt=replace(R,independently_witnessed=proof)
            ff=replace(OLD,conservative=safe)
            report=assess(C,NEW,ff,archive,restore,receipt)
            self.assertEqual(report.status=='paper_eligible',stat and compat and preserve and safe and proof)
