"""Three synthetic channel contracts; no external I/O except local fixture."""
import json
from pathlib import Path
FIXTURE=Path(__file__).with_name("cases.json")

def decode_adc(p):
    code=p.get("code")
    if p.get("format")!="raw" or p.get("unit")!="mV":
        return "reject",None
    if type(code) is not int or not 0<=code<16:
        return "reject",None
    return "ok",{"mV":(code-1)*20}

def decode_gpio(p):
    if p.get("path")!="sample":
        return "unknown",None
    logic=p.get("logic")
    if type(logic) is not int or logic not in (0,1) or p.get("active_low") is not True:
        return "reject",None
    return "ok",{"active":bool(logic),"level":"low" if logic else "high"}

def decode_spi(p):
    if p.get("complete") is None:
        return "unknown",None
    data=p.get("octets")
    if p.get("complete") is not True or p.get("order")!="big" or not isinstance(data,list) or len(data)!=2:
        return "reject",None
    if not all(type(x) is int and 0<=x<256 for x in data):
        return "reject",None
    return "ok",{"word":data[0]*256+data[1]}

DECODERS={"adc":decode_adc,"gpio":decode_gpio,"spi":decode_spi}

class Service:
    def __init__(self,era):
        self.era=era
        self.seen={era}
        self.water={}
    def bind(self,era):
        if era in self.seen:
            return "reject",None
        self.seen.add(era)
        self.era=era
        self.water.clear()
        return "bound",None
    def accept(self,c):
        name=c["channel"]
        if name not in DECODERS or c["era"]!=self.era or c["clock"]!="T" or c["config"]!=name+"-v1":
            return "reject",None
        seq=c["seq"]
        if type(seq) is not int or seq<0 or seq<=self.water.get(name,-1):
            return "reject",None
        stamp=c["sample"]
        if stamp is None:
            return "unknown",None
        age=c["now"]-stamp
        if age<0:
            return "reject",None
        if age>4:
            return "old",None
        status,value=DECODERS[name](c["payload"])
        if status=="ok":
            self.water[name]=seq
        return status,value

def report():
    f=json.loads(FIXTURE.read_text())
    service=Service("A")
    result=[]
    for name,changes in f["events"]:
        if name=="rebind":
            result.append(service.bind(changes["era"]))
        else:
            card=f["cards"][name]
            payload=card["payload"] | changes.get("payload",{})
            result.append(service.accept(card | changes | {"payload":payload}))
    return result

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True))
