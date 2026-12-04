import itertools
import unittest
from model import load,simulate


class Rttest(unittest.TestCase):
    def test_fixed(self):
        d=load()
        for mode,want in zip(d["modes"],["AAAHABBBB","AABHBAABB"]):
            self.assertEqual(simulate(d["tasks"],9,2,mode),(list(want),{"L":1}))

    def test_ticket_oracle(self):
        for arrival_a,arrival_b,rank_a,rank_b,size_a,size_b,quantum,mode in itertools.product(
            range(3),range(3),range(1,4),range(1,4),range(1,4),range(1,4),range(1,4),("fifo","rr")
        ):
            tasks=[("A",arrival_a,rank_a,size_a),("B",arrival_b,rank_b,size_b)]
            trace,tickets,ordinal=[],{},0
            for tick in range(7):
                for name,arrival,_,_ in tasks:
                    if arrival==tick:
                        tickets[name]=ordinal
                        ordinal+=1
                live=[(-rank,tickets[name],name,size) for name,arrival,rank,size in tasks if arrival<=tick and trace.count(name)<size]
                who=min(live)[2] if live else None
                trace.append(who)
                if who is not None and mode=="rr" and trace.count(who)%quantum==0:
                    tickets[who]=ordinal
                    ordinal+=1
            pending={name:size-trace.count(name) for name,_,_,size in tasks if size>trace.count(name)}
            self.assertEqual(simulate(tasks,7,quantum,mode),(trace,pending))

    def test_idle_and_missing_order_information(self):
        self.assertEqual(simulate([("A",2,2,1)],3,1,"rr"),([None,None,"A"],{}))
        self.assertEqual(simulate([("A",0,2,3),("B",0,1,1)],2,1,"rr"),(["A","A"],{"A":1,"B":1}))
        self.assertEqual(simulate([("B",0,4,1),("A",0,4,1)],2,2,"fifo"),(["B","A"],{}))
