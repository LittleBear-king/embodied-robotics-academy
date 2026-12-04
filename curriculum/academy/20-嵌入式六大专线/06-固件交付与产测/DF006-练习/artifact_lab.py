"""In-memory artifact naming and immutable identity, no real release service."""
from hashlib import sha256
import re

class Ledger:
    def __init__(self):
        self.objects, self.labels = {}, {}

    def add(self, data):
        identity = sha256(data).hexdigest()
        self.objects[identity] = data
        return identity

    def bind(self, label, identity):
        if not re.fullmatch(r"duck-ctrl/v[0-9]+\.[0-9]+/[a-z]+", label):
            return "INVALID_LABEL"
        if identity not in self.objects:
            return "UNKNOWN_CONTENT"
        if label in self.labels:
            return "REPEAT" if self.labels[label] == identity else "LABEL_CONFLICT"
        self.labels[label] = identity
        return "BOUND"

    def verify(self, label, data):
        return label in self.labels and self.labels[label] == sha256(data).hexdigest()
    
if __name__ == "__main__":
    bank = Ledger()
    a,b = b"cmd=1",b"cmd=2"
    k,j=bank.add(a),bank.add(b)
    s="duck-ctrl/v1.2/main"
    for label, ident, expected in [(s,k,"BOUND"),(s,k,"REPEAT"),(s,j,"LABEL_CONFLICT"),
            (s+"/preview",j,"INVALID_LABEL"),("duck-ctrl/v1.3/main","0"*64,"UNKNOWN_CONTENT"),
            ("duck-ctrl/v1.3/main",j,"BOUND")]:
        before=bank.labels.copy()
        found=bank.bind(label,ident)
        assert found==expected and (expected=="BOUND" or bank.labels==before)
        print(found)
    assert len(a)==len(b) and k!=j and bank.verify(s,a)
    assert not bank.verify(s,b)
    assert not bank.verify("duck-ctrl/v1.4/main",a)
    print("same length, different content verified")
