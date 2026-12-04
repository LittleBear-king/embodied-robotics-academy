"""Invented type tables and bounded classroom byte arrays; not a BTF loader."""
from itertools import product
from sys import argv
import json

TABLES={
    "paper-A":{7:("struct","paper_sample","duration",0,2)},
    "paper-B":{7:("enum","paper_state","tag",0,1),
               19:("struct","paper_sample","duration",32,4)},
}
CONTRACT={"paper-A":("us",1000),"paper-B":("ns",1)}

def evaluate(release,ident,unit,buffer,evidence):
    if release not in TABLES or ident not in TABLES[release]:
        return ["unknown","type_scope"]
    kind,name,field,bits,size=TABLES[release][ident]
    if (kind,name,field)!=("struct","paper_sample","duration") or bits%8:
        return ["unknown","definition"]
    if unit!=CONTRACT[release][0]:
        return ["unknown","semantic_unit"]
    offset=bits//8
    if len(buffer)<offset+size:
        return ["unknown","incomplete_record"]
    value=int.from_bytes(buffer[offset:offset+size],"little")*CONTRACT[release][1]
    if evidence=="no_receipt":
        return ["eligible","unresolved",value]
    if evidence=="loss_witness":
        return ["eligible","known_drop",value]
    if evidence=="saved":
        return ["eligible","saved",value]
    raise ValueError("paper verdict")

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    a=bytes((5,0))
    b=bytes((99,0,0,0,7,0,0,0))
    cards={
      "prior":evaluate("paper-A",7,"us",a,"saved"),
      "later":evaluate("paper-B",19,"ns",b,"saved"),
      "id_reused":evaluate("paper-B",7,"ns",b,"saved"),
      "wrong_unit":evaluate("paper-B",19,"us",b,"saved"),
      "short":evaluate("paper-B",19,"ns",b[:-1],"saved"),
      "unknown_release":evaluate("paper-C",7,"us",a,"saved"),
      "explicit_loss":evaluate("paper-B",19,"ns",b,"loss_witness"),
      "pending":evaluate("paper-B",19,"ns",b,"no_receipt"),
    }
    need(cards=={
      "prior":["eligible","saved",5000],"later":["eligible","saved",7],
      "id_reused":["unknown","definition"],"wrong_unit":["unknown","semantic_unit"],
      "short":["unknown","incomplete_record"],"unknown_release":["unknown","type_scope"],
      "explicit_loss":["eligible","known_drop",7],"pending":["eligible","unresolved",7]},"manual")
    grid=0
    for release,i,unit,data,evidence in product(("paper-A","paper-B","paper-C"),(7,19),
          ("us","ns"),(a,b,b[:-1]),("saved","loss_witness","no_receipt")):
        actual=evaluate(release,i,unit,data,evidence)
        if release=="paper-A" and i==7 and unit=="us":
            expect=(5 if data==a else 99)*1000
        elif release=="paper-B" and i==19 and unit=="ns" and data==b:
            expect=7
        else:
            expect=None
        if expect is None:
            need(actual[0]=="unknown","gate")
        else:
            status={"saved":"saved","loss_witness":"known_drop","no_receipt":"unresolved"}[evidence]
            need(actual==["eligible",status,expect],"value")
        grid+=1
    return {"cards":cards,"grids":grid,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
