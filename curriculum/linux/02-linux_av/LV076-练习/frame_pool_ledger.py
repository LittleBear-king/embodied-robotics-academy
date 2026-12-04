"""Fixed symbolic slot ledger. No actual frames, devices, clocks, or network."""
import argparse
import json
from dataclasses import dataclass, field, replace
from itertools import combinations_with_replacement, product


NAMES = """
requested-not-granted wrong-type unknown-type refs-still-live work-still-live
early-consume wrong-generation old-serial wrong-holder duplicate-return
duplicate-completion intake-closed destroy-live overlap-budget
fallback-not-authorized fallback-no-source fallback-alias fallback-no-contract
fallback-too-late outside-pool same-generation-reconfigure wrong-frame fallback-same-slot-new-serial
""".split()
REASONS = {name: 231+i for i, name in enumerate(NAMES)}


class Refused(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


@dataclass(frozen=True)
class Token:
    pool: str
    generation: int
    slot: int
    serial: int
    frame: str

    def receipt(self):
        return [self.pool, self.generation, self.slot, self.serial, self.frame]


@dataclass
class Slot:
    kind: str | None
    size: int
    token: Token | None = None
    refs: set = field(default_factory=set)
    work: set = field(default_factory=set)
    returned: set = field(default_factory=set)
    completed: set = field(default_factory=set)

    def idle(self):
        return not self.refs and not self.work


class Pool:
    def __init__(self, name, generation, specs):
        self.name = name
        self.generation = generation
        self.slots = [Slot(*spec) for spec in specs]
        self.accepting = True
        self.destroyed = False

    def resident(self):
        return 0 if self.destroyed else sum(slot.size for slot in self.slots)

    def matches(self, kind):
        return sum(slot.kind == kind for slot in self.slots)

    def slot(self, index):
        need(0 <= index < len(self.slots), "outside-pool")
        return self.slots[index]

    def issue(self, index, frame, kind, *, generation=None):
        need(self.accepting, "intake-closed")
        need(generation in (None, self.generation), "wrong-generation")
        slot = self.slot(index)
        need(slot.kind is not None, "unknown-type")
        need(slot.kind == kind, "wrong-type")
        need(not slot.refs, "refs-still-live")
        need(not slot.work, "work-still-live")
        serial = 1 if slot.token is None else slot.token.serial+1
        slot.token = Token(self.name,self.generation,index,serial,frame)
        slot.refs = {"client"}
        slot.work = {"decode"}
        slot.returned.clear()
        slot.completed.clear()
        return slot.token

    def target(self, token):
        need(not self.destroyed and token.pool == self.name and
             token.generation == self.generation, "wrong-generation")
        slot = self.slot(token.slot)
        need(slot.token is not None and slot.token.serial == token.serial, "old-serial")
        need(slot.token.frame == token.frame, "wrong-frame")
        return slot

    def retain(self, token, role):
        slot = self.target(token)
        # Only delegated by a current client; idle storage cannot be revived.
        need("client" in slot.refs and role not in slot.refs | slot.returned, "wrong-holder")
        need("decode" in slot.completed, "early-consume")
        slot.refs.add(role)

    def release(self, token, role):
        slot = self.target(token)
        need(role not in slot.returned, "duplicate-return")
        need(role in slot.refs, "wrong-holder")
        slot.refs.remove(role)
        slot.returned.add(role)

    def submit(self, token, job):
        slot = self.target(token)
        need("client" in slot.refs and job not in slot.work | slot.completed, "wrong-holder")
        need("decode" in slot.completed, "early-consume")
        slot.work.add(job)

    def complete(self, token, job):
        slot = self.target(token)
        need(job not in slot.completed, "duplicate-completion")
        need(job in slot.work, "wrong-holder")
        slot.work.remove(job)
        slot.completed.add(job)

    def stop(self):
        self.accepting = False

    def destroy(self):
        need(not self.accepting and all(slot.idle() for slot in self.slots), "destroy-live")
        self.destroyed = True


def require_grant(pool, minimum):
    need(pool.matches("T") >= minimum, "requested-not-granted")


def transition(old, generation, specs, capacity_bytes):
    need(not old.accepting, "intake-closed")
    need(generation > old.generation, "same-generation-reconfigure")
    need(old.resident() + sum(size for _, size in specs) <= capacity_bytes, "overlap-budget")
    return Pool(old.name,generation,specs)


COSTS = (2, 4, 3, 1)
OLD = ("hw",7,0,1,"F0")
NEW = ("sw",7,0,1,"F0")


@dataclass(frozen=True)
class Fallback:
    permitted: bool = True
    source_proven: bool = True
    target: tuple = NEW
    contract: bool = True
    cleanup: bool = True
    remaining: int = 10


def fallback(spec):
    need(spec.permitted, "fallback-not-authorized")
    need(spec.source_proven, "fallback-no-source")
    # Different allocation family here; same frame identity remains essential.
    need(spec.target[:4] != OLD[:4], "fallback-alias")
    need(spec.target[:3] != OLD[:3], "fallback-same-slot-new-serial")
    need(spec.target[0] == "sw" and spec.target[-1] == OLD[-1] and spec.contract and spec.cleanup,
         "fallback-no-contract")
    need(spec.remaining >= sum(COSTS), "fallback-too-late")
    return spec.target


def schedule(pairs, capacity):
    # Every accepted interval privately leases one surface until its last obligation.
    ends = [0]*capacity
    rows = []
    peak = 0
    for frame,(start,end) in enumerate(pairs):
        free = next((i for i,x in enumerate(ends) if x <= start),None)
        if free is not None:
            ends[free] = end
        rows.append([frame,start,end if free is not None else None,free])
        peak = max(peak,sum(x > start for x in ends))
    return rows,peak


def lifetimes(start,span):
    return [(start,start+2),(start+2,start+5),(start+2,start+span)]


def sweep_schedule():
    count = 0
    for capacity, starts, durations in product(range(1,4),
                 combinations_with_replacement(range(5),4), product(range(1,4),repeat=4)):
        ends = [start+d for start,d in zip(starts,durations)]
        rows, peak = schedule(zip(starts,ends),capacity)
        cells = [set() for _ in range(8)]
        expected = []
        for i,(a,b) in enumerate(zip(starts,ends)):
            available = set(range(capacity))-cells[a]
            chosen = min(available) if available else None
            expected.append([i,a,b if available else None,chosen])
            if available:
                for t in range(a,b):
                    cells[t].add(chosen)
        need(rows == expected and peak == max(map(len,cells)), "schedule sweep")
        count += 1
    return count


def sweep_reuse():
    count = 0
    for same_gen, typed, unref, done, open_gate in product((False,True),repeat=5):
        pool = Pool("grid",1,(("T" if typed else "S",64),))
        slot = pool.slot(0)
        if not unref:
            slot.refs.add("fixture-ref")
        if not done:
            slot.work.add("fixture-job")
        if not open_gate:
            pool.stop()
        try:
            pool.issue(0,"F1","T",generation=1 if same_gen else 0)
        except Refused:
            passed = False
        else:
            passed = True
        need(passed == all((same_gen,typed,unref,done,open_gate)), "reuse sweep")
        count += 1
    return count


def sweep_fallback():
    count = 0
    for permitted, source, fresh, contract, cleanup in product((False,True),repeat=5):
        got = []
        for remaining in (9,10,11):
            try:
                fallback(Fallback(permitted,source,NEW if fresh else OLD,contract,cleanup,remaining))
            except Refused:
                got.append(False)
            else:
                got.append(True)
        blocking = False in (permitted,source,fresh,contract,cleanup)
        need(got == ([False,False,False] if blocking else [False,True,True]), "fallback sweep")
        count += 1
    return count


def inventory():
    return Pool("inventory",7,(("T",64),)*4+(("S",48),(None,40)))


def lease_fixture():
    pool = Pool("shared",7,(("T",64),))
    old = pool.issue(0,"F0","T")
    early_idle = pool.slot(0).idle()
    pool.complete(old,"decode")
    pool.retain(old,"preview")
    pool.submit(old,"encode")
    pool.release(old,"client")
    pool.release(old,"preview")
    return pool,old,early_idle


def old_fixture():
    old = Pool("swap",7,(("T",64),)*2)
    tok = old.issue(0,"Q0","T")
    old.stop()
    return old,tok


def rejects_reason(fn,reason):
    try:
        fn()
    except Refused as exc:
        need(str(exc)==reason, str(exc))
        return False
    return True


def evidence():
    inv = inventory()
    require_grant(inv,4)
    result = {}
    for label,span in (("short",6),("long",8)):
        starts = (0,2,4,6,7,8)
        pairs = [(start,max(b for _,b in lifetimes(start,span))) for start in starts]
        rows,peak = schedule(pairs,inv.matches("T"))
        result[label] = {"rows":rows,"peak":peak,"free_other_types":[4,5],
                         "accepted":sum(row[-1] is not None for row in rows)}
    roles = lifetimes(0,8)
    counts = [b-a for a,b in roles]
    resident = {t for a,b in roles for t in range(a,b)}
    pool,old,early_idle = lease_fixture()
    slot = pool.slot(0)
    before = {"refs":sorted(slot.refs),"work":sorted(slot.work)}
    late_idle = slot.idle()
    pool.complete(old,"encode")
    final_idle = slot.idle()
    new = pool.issue(0,"F1","T")
    old_pool,old_tok = old_fixture()
    old_bytes = old_pool.resident()
    new_specs = (("S",48),)*2
    new_pool = transition(old_pool,8,new_specs,224)
    new_tok = new_pool.issue(0,"Q1","S")
    new_bytes = new_pool.resident()
    short = rejects_reason(lambda:transition(old_pool,8,new_specs,223),"overlap-budget")
    old_pool.complete(old_tok,"decode")
    old_pool.release(old_tok,"client")
    old_pool.destroy()
    # Same dry-run scenario, not a claim that these alternative pools coexist.
    drained = transition(old_pool,8,new_specs,223)
    copy = fallback(Fallback())
    return {
        "schedule":result,
        "capacity":{"asked_T":5,"granted_T":inv.matches("T"),"confirmed_S":inv.matches("S"),
                    "unknown":sum(s.kind is None for s in inv.slots),
                    "registered":len(inv.slots),"held_bytes":inv.resident()},
        "occupancy":{"surface_ticks":len(resident),"role_sum":sum(counts),
                     "role_ticks":counts,"shared_after_decode":[roles[1][0],roles[1][1]]},
        "leases":{"old":old.receipt(),"new":new.receipt(),"before_completion":before,
                  "free_at":[early_idle,late_idle,final_idle],"same_slot":old.slot==new.slot},
        "migration":{"old_bytes":old_bytes,"new_bytes":new_bytes,"overlap_bytes":old_bytes+new_bytes,
                     "overlap_at_224":new_pool.generation==8,"overlap_at_223":short,
                     "old_intake_closed":not old_pool.accepting,"after_drain_bytes":drained.resident(),
                     "old_token":old_tok.receipt(),"new_token":new_tok.receipt()},
        "fallback":{"budget":sum(COSTS),"exact":copy==NEW,
                    "short":rejects_reason(lambda:fallback(Fallback(remaining=9)),"fallback-too-late"),
                    "changes_provenance":copy[0]!=OLD[0],"equivalence":"requires-independent-proof"},
        "grids":{"schedules":sweep_schedule(),"reuse_masks":sweep_reuse(),"fallback_masks":sweep_fallback()},
    }


def counterexample(name):
    if name in ("requested-not-granted","wrong-type","unknown-type","outside-pool"):
        pool = inventory()
        if name == "requested-not-granted":
            require_grant(pool,5)
        else:
            pool.issue({"wrong-type":4,"unknown-type":5,"outside-pool":6}[name],"F","T")
    elif name in ("intake-closed","destroy-live","overlap-budget","same-generation-reconfigure"):
        p,_ = old_fixture()
        if name == "intake-closed":
            p.issue(1,"Q1","T")
        elif name == "destroy-live":
            p.destroy()
        else:
            transition(p,7 if name=="same-generation-reconfigure" else 8,(("S",48),)*2,223)
    elif name.startswith("fallback"):
        changes = {"fallback-not-authorized":{"permitted":False},
                   "fallback-no-source":{"source_proven":False},"fallback-alias":{"target":OLD},
                   "fallback-no-contract":{"contract":False},"fallback-too-late":{"remaining":9},
                   "fallback-same-slot-new-serial":{"target":(*OLD[:3],2,OLD[-1])}}
        fallback(replace(Fallback(),**changes[name]))
    elif name in ("work-still-live","old-serial"):
        pool,token,_ = lease_fixture()
        if name == "work-still-live":
            pool.issue(0,"F1","T")
        else:
            pool.complete(token,"encode")
            fresh=pool.issue(0,"F1","T")
            need(fresh != token, "bad serial fixture")
            pool.complete(token,"decode")
    else:
        pool = Pool("single",7,(("T",64),))
        token = pool.issue(0,"F0","T")
        if name == "refs-still-live":
            pool.complete(token,"decode")
            pool.issue(0,"F1","T")
        elif name == "early-consume":
            pool.retain(token,"preview")
        elif name == "wrong-generation":
            pool.release(replace(token,generation=6),"client")
        elif name == "wrong-holder":
            pool.release(token,"preview")
        elif name == "duplicate-return":
            pool.release(token,"client")
            pool.release(token,"client")
        elif name == "duplicate-completion":
            pool.complete(token,"decode")
            pool.complete(token,"decode")
        elif name == "wrong-frame":
            pool.complete(replace(token,frame="F1"),"decode")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence",action="store_true")
    mode.add_argument("--reject",choices=NAMES)
    args=parser.parse_args()
    try:
        if args.evidence:
            print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
            return 0
        counterexample(args.reject)
    except Refused as exc:
        if str(exc)==args.reject:
            print("REJECT",str(exc))
            return REASONS[str(exc)]
        print("UNVERIFIED",str(exc))
        return 70
    print("UNEXPECTED_ACCEPT",args.reject)
    return 70


if __name__ == "__main__":
    raise SystemExit(main())
