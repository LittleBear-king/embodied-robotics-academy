from copy import deepcopy
from hashlib import sha256
from itertools import combinations,product
import json
from pathlib import Path
import unittest
from model import audit,closure

D=json.loads(Path(__file__).with_name("cases.json").read_text())
ROLES=sorted(D["recipe"]["pinned"])


class PackageTest(unittest.TestCase):
    def test_default(self):
        d=deepcopy(D)
        self.assertEqual(audit(**d),("paper-ready",ROLES,[]))
        self.assertEqual(d,D)

    def test_graph_and_scopes(self):
        d=deepcopy(D);d["bundle"]["attachments"].pop("单位")
        self.assertEqual(audit(**d)[0],"bundle-scope")
        d=deepcopy(D);d["recipe"]["graph"]["单位"].append("入口")
        self.assertEqual(audit(**d)[2],[("cycle","入口")])
        d=deepcopy(D);d["recipe"]["graph"]["解释"].append("未声明")
        self.assertEqual(audit(**d)[2],[("undeclared","未声明")])
        d=deepcopy(D);d["recipe"]["pinned"].pop("单位")
        self.assertEqual(audit(**d)[0],"pinned-scope")

    def test_target_and_source(self):
        d=deepcopy(D);d["target"]=None
        self.assertEqual(audit(**d)[0],"target-unproved")
        d=deepcopy(D);d["target"]["environment"]="旧"
        self.assertEqual(audit(**d)[0],"target-identity")
        d=deepcopy(D);d["target"]["provides"]["abi"]="别的接口"
        self.assertEqual(audit(**d),("target-mismatch",ROLES,["abi"]))
        d=deepcopy(D);d["bundle"]["identity"][1]="旧配方"
        self.assertEqual(audit(**d)[0],"bundle-identity")

    def test_hashes(self):
        d=deepcopy(D);a=d["bundle"]["attachments"]["入口"];a["text"]="另一纸"
        self.assertEqual(audit(**d)[2],[("入口","integrity")])
        a["digest"]=sha256(a["text"].encode("utf-8")).hexdigest()
        self.assertEqual(audit(**d)[2],[("入口","changed-pin")])

    def test_independent_all_dags(self):
        nodes=list("abcd");edges=list(combinations(nodes,2));n=0
        for mask,start_mask in product(range(64),range(1,16)):
            es={e for i,e in enumerate(edges) if mask&(1<<i)}
            roots=[v for i,v in enumerate(nodes) if start_mask&(1<<i)]
            # Independent oracle enumerates increasing node sequences as paths.
            paths=[p for k in range(1,5) for p in combinations(nodes,k)
                   if p[0] in roots and all(pair in es for pair in zip(p,p[1:]))]
            oracle={p[-1] for p in paths}
            graph={v:sorted(b for a,b in es if a==v) for v in nodes}
            self.assertEqual(closure(roots,graph),(oracle,[]))
            n+=1
        self.assertEqual(n,960)

    def test_malformed(self):
        for r,g in (([],{"a":[]}),(["a","a"],{"a":[]}),(["a"],{"a":["x","x"]})):
            with self.assertRaises(ValueError):
                closure(r,g)


if __name__=="__main__":
    unittest.main()
