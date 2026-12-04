"""Build tiny synthetic ZIPs in memory; no commands, device, clock or path access."""
from hashlib import sha256
from io import BytesIO
from itertools import product
from zipfile import ZipFile, ZipInfo, ZIP_STORED

FIXED=(2001,1,1,0,0,0)

def archive(root, stamp, payload, stable_path, stable_time):
    output=BytesIO()
    name="src/unit.txt" if stable_path else root+"/src/unit.txt"
    item=ZipInfo(name,FIXED if stable_time else stamp)
    item.create_system=3
    item.external_attr=0o100644<<16
    with ZipFile(output,"w",compression=ZIP_STORED) as z:
        z.writestr(item,payload)
    return output.getvalue()

def inspect(data):
    with ZipFile(BytesIO(data)) as z:
        (i,)=z.infolist()
        return i.filename,i.date_time,z.read(i)

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))

args=(("/draft-A",(2024,1,1,0,0,0)),("/draft-B",(2024,1,2,0,0,0)))
for p,t in product((False,True),repeat=2):
    a,b=(archive(r,s,b"BIRD",p,t) for r,s in args)
    differences=tuple(x!=y for x,y in zip(inspect(a),inspect(b)))
    check(differences,(not p,not t,False))
    check(a==b,p and t)
    print("stable",p,t,"same",a==b,"diff",differences)

count=0
for r,s,body,p,t in product(
    ("/draft-A","/draft-B","/draft-C"), (FIXED,args[0][1],args[1][1]),
    (b"BIRD",b"bird",b""),(False,True),(False,True)):
    actual=archive(r,s,body,p,t)
    known_names={True:"src/unit.txt",False:r+"/src/unit.txt"}
    dates={True:FIXED,False:s}
    check(inspect(actual),(known_names[p],dates[t],body))
    count+=1

reference=archive(*args[0],b"BIRD",True,True)
changed=archive(*args[1],b"bird",True,True)
check(reference==changed,False)
check(inspect(reference)[:2],inspect(changed)[:2])
print("payload-change",reference!=changed)
print("gold",sha256(reference).hexdigest())
print(f"PASS 5 fixed, {count} independent")
