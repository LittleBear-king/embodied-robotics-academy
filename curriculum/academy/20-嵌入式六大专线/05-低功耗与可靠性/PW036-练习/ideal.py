"""Ideal paper sources. No battery wiring or device operations."""
from dataclasses import dataclass
import unittest

@dataclass(frozen=True)
class Source:
    voltage:int    # mV
    charge:int     # mAh
    current:int    # mA; paper instantaneous limit

def account(rows, mode, demand):
    if mode not in {"SERIES","PARALLEL"} or type(demand) is not int or demand<0:
        raise ValueError("invalid mode or demand")
    if not rows: return "NO_MODEL",None
    for s in rows:
        if any(type(x) is not int or x<=0 for x in (s.voltage,s.charge,s.current)):
            raise ValueError("positive integer quantities required")
    if mode=="SERIES":
        voltage=sum(s.voltage for s in rows)
        charge=min(s.charge for s in rows)
        cap=min(s.current for s in rows)
    else:
        voltages={s.voltage for s in rows}
        if len(voltages)!=1:
            return "INCOMPATIBLE_IDEAL_PLATEAUS",None
        voltage=rows[0].voltage
        charge=sum(s.charge for s in rows)
        cap=sum(s.current for s in rows)
    # Separate independent limits: capacity is not promised at peak current.
    return ("CURRENT_WITHIN" if demand<=cap else "CURRENT_OVER",
            (voltage,charge,voltage*charge,cap,voltage*demand))

class Cases(unittest.TestCase):
    def test_identical(self):
        rows=[Source(3000,500,400)]*2
        self.assertEqual(account(rows,"SERIES",400),
            ("CURRENT_WITHIN",(6000,500,3000000,400,2400000)))
        self.assertEqual(account(rows,"PARALLEL",800),
            ("CURRENT_WITHIN",(3000,1000,3000000,800,2400000)))
        self.assertEqual(account(rows,"PARALLEL",801)[0],"CURRENT_OVER")
    def test_unequal(self):
        rows=[Source(3000,500,400),Source(2000,300,200)]
        self.assertEqual(account(rows,"SERIES",200),
            ("CURRENT_WITHIN",(5000,300,1500000,200,1000000)))
        self.assertEqual(account(rows,"PARALLEL",10),("INCOMPATIBLE_IDEAL_PLATEAUS",None))
        self.assertEqual(account([rows[0],Source(3000,300,200)],"PARALLEL",600),
            ("CURRENT_WITHIN",(3000,800,2400000,600,1800000)))
    def test_edge_and_no_model(self):
        self.assertEqual(account([],"SERIES",0),("NO_MODEL",None))
        self.assertEqual(account([Source(3000,500,400)],"SERIES",0)[1][-1],0)
        for rows,demand in [([Source(3000,0,400)],0),([Source(3000,5,True)],0),
                            ([Source(3000,5,1)],True)]:
            with self.assertRaises(ValueError): account(rows,"SERIES",demand)
if __name__=="__main__":
    unittest.main()
