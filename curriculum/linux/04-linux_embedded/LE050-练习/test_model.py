from itertools import product
import json
import unittest
from model import Service,report,FIXTURE,decode_adc,decode_gpio,decode_spi
CARDS=json.loads(FIXTURE.read_text())["cards"]

class LayerTests(unittest.TestCase):
    def test_baseline(self):
        r=report()
        self.assertEqual(r[:3],[("ok",{"mV":120}),("ok",{"active":True,"level":"low"}),
                                ("ok",{"word":3106})])
        self.assertEqual([x[0] for x in r[3:]],
                         ["reject","unknown","unknown","reject","bound","reject","ok"])
        self.assertTrue(all(v is None for s,v in r if s!="ok"))
    def test_gate_oracle(self):
        for channel,era,clock,config,now,stamp in product(CARDS,("A","B"),("T","U"),
                (True,False),range(4,8),(None,0,1,2,3,4,5,6,7,8)):
            base=CARDS[channel]
            valid_times=set(range(now-4,now+1))
            if (era,clock,config)!=("A","T",True):
                state="reject"
            elif stamp is None:
                state="unknown"
            elif stamp in valid_times:
                state="ok"
            elif stamp>max(valid_times):
                state="reject"
            else:
                state="old"
            altered=base | dict(era=era,clock=clock,config=base["config"] if config else "alien",
                                now=now,sample=stamp)
            self.assertEqual(Service("A").accept(altered)[0],state)
    def test_adc_oracle_and_units(self):
        for code,mv in enumerate(range(-20,281,20)):
            self.assertEqual(decode_adc({"code":code,"format":"raw","unit":"mV"}),("ok",{"mV":mv}))
        self.assertEqual(decode_adc({"code":7,"format":"raw","unit":"V"}),("reject",None))
        self.assertEqual(decode_adc({"code":7,"format":"processed","unit":"mV"}),("reject",None))
    def test_other_decoders(self):
        for bit,active,level in [(0,False,"high"),(1,True,"low")]:
            self.assertEqual(decode_gpio({"path":"sample","logic":bit,"active_low":True}),
                             ("ok",{"active":active,"level":level}))
        for a,b in product((0,1,12,34,127,255),repeat=2):
            positional=int(bytes([a,b]).hex(),16)
            self.assertEqual(decode_spi({"complete":True,"order":"big","octets":[a,b]}),
                             ("ok",{"word":positional}))
        self.assertEqual(decode_spi({"complete":None,"order":"big","octets":[12,34]}),("unknown",None))
    def test_duplicate_by_channel_only(self):
        m=Service("A")
        self.assertEqual(m.accept(CARDS["adc"])[0],"ok")
        self.assertEqual(m.accept(CARDS["gpio"])[0],"ok")
        self.assertEqual(m.accept(CARDS["adc"]),("reject",None))
    def test_failed_record_does_not_commit(self):
        m=Service("A")
        c=CARDS["spi"]
        self.assertEqual(m.accept(c | {"payload":c["payload"]|{"order":"little"}}),("reject",None))
        self.assertEqual(m.accept(c)[0],"ok")
        self.assertEqual(m.bind("B"),("bound",None))
        self.assertEqual(m.bind("A"),("reject",None))
