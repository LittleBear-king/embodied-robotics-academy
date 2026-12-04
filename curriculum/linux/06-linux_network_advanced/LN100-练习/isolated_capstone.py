"""Read only the three fixed synthetic companion files; no devices or network."""
from dataclasses import dataclass, replace
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys
import unittest

PIN="eda26b70a4775112466be8d3a792763179bf099966b66f1c89e7acfbbcdb18f6"
ASSETS=("contract.json","case.json")


def digest(data):
    return sha256(data).hexdigest()


def obj(data):
    def unique(pairs):
        d={}
        for key,v in pairs:
            if key in d:
                raise ValueError("duplicate JSON key")
            d[key]=v
        return d
    return json.loads(data.decode("utf-8"),object_pairs_hook=unique,
                      parse_constant=lambda _:(_ for _ in ()).throw(ValueError("non-JSON constant")))


def require(lock, data, trusted_pin=PIN):
    if digest(lock)!=trusted_pin:
        raise ValueError("different release lock")
    meta=obj(lock)
    if set(meta)!=set(ASSETS) or set(data)!=set(ASSETS):
        raise ValueError("different asset set")
    if any(meta[k]!=digest(data[k]) for k in ASSETS):
        raise ValueError("asset bytes do not match lock")
    return [obj(data[k]) for k in ASSETS]


def fixture():
    folder=Path(__file__).resolve().parent
    return (folder/"release_lock.json").read_bytes(),{k:(folder/k).read_bytes() for k in ASSETS}


@dataclass(frozen=True)
class Row:
    id: str
    role: str
    arrival: int
    size: int
    body: str


def run(rows, cap, budgets, roles):
    seen=set()
    if not budgets or sorted(roles)!=["A","B"] or any(type(x) is not int or x<0 for x in (cap,*budgets)):
        raise ValueError("invalid paper queue")
    for r in rows:
        if (r.role not in roles or not r.id or r.id in seen or type(r.arrival) is not int
              or not 0<=r.arrival<len(budgets) or type(r.size) is not int or r.size<1):
            raise ValueError("invalid offer")
        seen.add(r.id)
    q=[]
    rejected=[]
    accepted=[]
    finished={}
    ticks=[]
    for t,b in enumerate(budgets):
        offered=sorted((r for r in rows if r.arrival==t),key=lambda r:(roles.index(r.role),r.id))
        for r in offered:
            if sum(x.size for x in q)+r.size<=cap:
                q.append(r)
                accepted.append(r.id)
            else:
                rejected.append(r.id)
        peak=sum(x.size for x in q)
        while q and q[0].size<=b:
            r=q.pop(0)
            b-=r.size
            finished[r.id]=t+1
        ticks.append((peak,sum(x.size for x in q)))
    sizes={r.id:r.size for r in rows}
    accounted=sum(sizes[k] for k in finished)+sum(r.size for r in q)
    return {"accepted":accepted,"rejected":rejected,"finished":finished,"pending":[r.id for r in q],
            "ticks":ticks,"conserved":len(rows)==len(rejected)+len(finished)+len(q)
            and sum(sizes[k] for k in accepted)==accounted}


def independent_ring(rows, cap, budgets, roles):
    ring=[]
    done={}
    rejected=set()
    for time,budget in enumerate(budgets):
        for role in roles:
            for r in sorted(rows,key=lambda r:r.id):
                if r.arrival==time and r.role==role:
                    trial=ring+[r.id]*r.size
                    if len(trial)<=cap:
                        ring=trial
                    else:
                        rejected.add(r.id)
        cut=min(len(ring),budget)
        while cut and cut<len(ring) and ring[cut-1]==ring[cut]:
            cut-=1
        for key in set(ring[:cut]):
            done[key]=time+1
        ring=ring[cut:]
    return done,rejected,set(ring)


def reconcile(expected, restart):
    front=restart["checkpoint"]
    if type(front) is not int or not 0<=front<=len(expected):
        raise ValueError("invalid checkpoint")
    stable={}
    for seq,key,body in restart["durable"]:
        if (type(seq) is not int or not 1<=seq<=len(expected) or seq in stable or
            (key,body)!=expected[seq-1]):
            raise ValueError("conflicting durable witness")
        stable[seq]=(key,body)
    if not all(i in stable for i in range(1,front+1)):
        raise ValueError("checkpoint ahead of durable frontier")
    actions=[]
    for i in range(front+1,len(expected)+1):
        if i in stable:
            actions.append((i,"already_committed"))
        else:
            stable[i]=expected[i-1]
            actions.append((i,"commit_once_in_model"))
    return {"frontier":len(expected),"actions":actions,"count":len(stable)}


def evaluate(c, p):
    if c["scope"]!="offline-only" or p["epoch"]!=c["epoch"] or c["model"]!="arrival-before-service-fifo-whole-record":
        raise ValueError("not this exercise boundary")
    needed={"locked-input","identity","byte-conservation","regression-detection","recovery"}
    if set(c["required_proofs"])!=needed:
        raise ValueError("different proof scope")
    rows=[Row(**r) for r in p["rows"]]
    keys={r.id for r in rows}
    imported=p["imported"]
    if set(imported)!=keys:
        raise ValueError("provenance gap")
    a=run(rows,c["capacity"],c["budget"],c["baseline_tie"])
    b=run(rows,c["capacity"],c["budget"],c["candidate_tie"])
    if not a["conserved"] or not b["conserved"]:
        raise ValueError("paper conservation failed")
    lost=sorted(set(a["finished"])-set(b["finished"]))
    new=sorted(set(b["finished"])-set(a["finished"]))
    tail=lambda s:max((s["finished"][r.id]-r.arrival for r in rows if r.id in s["finished"]),default=None)
    by={r.id:r.body for r in rows}
    stable_order=sorted(a["finished"],key=lambda key:(a["finished"][key],key))
    restored=reconcile(tuple((k,by[k]) for k in stable_order),p["restart"])
    return {"exercise":c["exercise"],"package_verdict":"FIXTURE_REPLAYED",
            "candidate_verdict":"REGRESSION" if lost else "NO_LOST_FIXTURE_ID",
            "offered":len(rows),"import_rows":len(imported),"duplicate_imports":len(imported)-len(keys),
            "baseline":a,"candidate":b,"observed_tail_pair":[tail(a),tail(b)],
            "lost":lost,"new":new,"recovery":restored,"unverified":c["unverified"],
            "production_release_approved":False}


def report():
    lock,blobs=fixture()
    return evaluate(*require(lock,blobs))


class Tests(unittest.TestCase):
    def test_fixed_capstone(self):
        r=report()
        self.assertEqual(r["offered"],4)
        self.assertEqual(r["duplicate_imports"],1)
        self.assertEqual(r["baseline"]["finished"],{"A1":1,"B1":2,"A2":3})
        self.assertEqual(r["candidate"]["finished"],{"B1":1,"A1":2,"B2":3})
        self.assertEqual(r["observed_tail_pair"],[2,2])
        self.assertEqual(r["lost"],["A2"])
        self.assertEqual(r["new"],["B2"])
        self.assertEqual(r["candidate_verdict"],"REGRESSION")
        self.assertEqual(r["recovery"],{"frontier":3,"actions":[(2,"already_committed"),(3,"commit_once_in_model")],"count":3})
        self.assertFalse(r["production_release_approved"])

    def test_locked_negative_cases(self):
        lock,blobs=fixture()
        for l,d in ((lock+b" ",blobs),(lock,{"case.json":blobs["case.json"]}),
            (lock,dict(blobs,**{"case.json":blobs["case.json"]+b" "})),
            (lock,dict(blobs,**{"unknown.json":b"{}"}))):
            with self.assertRaises(ValueError):
                require(l,d)

    def test_oracle_and_conservation(self):
        lock,blobs=fixture()
        c,p=require(lock,blobs)
        base=[Row(**r) for r in p["rows"]]
        for ts,roles,cap in product(product(range(2),repeat=4),(c["baseline_tie"],c["candidate_tie"]),range(3,8)):
            rows=[replace(r,arrival=t) for r,t in zip(base,ts)]
            observed=run(rows,cap,c["budget"],roles)
            done,refused,wait=independent_ring(rows,cap,c["budget"],roles)
            self.assertEqual(observed["finished"],done)
            self.assertEqual(set(observed["rejected"]),refused)
            self.assertEqual(set(observed["pending"]),wait)
            self.assertTrue(observed["conserved"])

    def test_recovery_counterexamples(self):
        expect=(("A1","x"),("B1","y"))
        lonely={"checkpoint":2,"durable":[[1,"A1","x"]]}
        with self.assertRaises(ValueError):
            reconcile(expect,lonely)
        with self.assertRaises(ValueError):
            reconcile(expect,{"checkpoint":1,"durable":[[1,"A1","other"]]})
        for cp in (0,1,2):
            self.assertEqual(reconcile(expect,{"checkpoint":cp,"durable":[[1,"A1","x"],[2,"B1","y"]]})["count"],2)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
