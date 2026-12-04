"""Synthetic timestamp metadata and provenance only; no devices, time APIs, or media."""
import argparse
import copy
import json

TYPE_MASK, EVENT_MASK = 0xE000, 0x70000
MONO, COPY, SOE = 0x2000, 0x4000, 0x10000
A, B = "paper-A", "paper-B"
CASES = ("stable", "different-event", "different-domain", "unknown", "copied", "reserved", "generation")
REJECT = {
    "erase-zero-eof": (241, "event-claim"),
    "all-zero-is-empty": (242, "absent-packet"),
    "unknown-as-mono": (243, "clock-claim"),
    "mixed-event-delta": (244, "pair-claim"),
    "mixed-domain-delta": (245, "pair-claim"),
    "copy-timestamp-mismatch": (246, "copy-stamp"),
    "copy-no-edge": (247, "copy-edge"),
    "copy-wrong-edge": (248, "copy-parent"),
    "copy-as-age": (249, "age-claim"),
    "old-generation-delta": (250, "pair-claim"),
    "within-stream-flip": (251, "flags-change"),
    "bad-timeval": (252, "timeval"),
    "reserved-as-eof": (253, "event-claim"),
    "negative-age": (254, "age-order"),
    "wrong-api-soe": (255, "event-type"),
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def action(kind, **keys):
    return dict(action=kind, **keys)


def declare(key, domain=A, role="capture"):
    return action("declare", scope=key, domain=domain, role=role)


def time_us(raw):
    seconds, micros = raw
    check(type(seconds) is int and type(micros) is int and seconds >= 0
          and 0 <= micros < 1_000_000, "timeval")
    return seconds*1_000_000+micros


def flags_of(raw):
    check(type(raw) is int and 0 <= raw <= 0xFFFFFFFF, "flags")
    return ({0:"UNKNOWN", MONO:"MONOTONIC", COPY:"COPY"}.get(raw & TYPE_MASK, "RESERVED"),
            {0:"EOF", SOE:"SOE"}.get(raw & EVENT_MASK, "RESERVED"))


def stamp(name, key, raw=(2,0), flags=MONO, clock="MONOTONIC", event="EOF", age=10000,
          dq=2010000, seq=0, parent=None):
    return action("frame", id=name, scope=key, raw_stamp=raw, flags=flags, index=0,
                  sequence=seq, clock=clock, event=event, age=age, dq_us=dq,
                  dq_domain=A, parent=parent)


def comparison(left, right, delta=None, why=None):
    return action("pair", left=left, right=right, expect={"delta_us":delta, "reason":why})


def fixtures(case):
    s, t = ("cap", 7), ("alt", 7)
    if case == "stable":
        return [declare(s), action("absent", scope=s, packet=None), stamp("f0", s),
                stamp("f1", s, raw=(2,33333), flags=MONO|0x8, age=13667, dq=2047000, seq=1),
                comparison("f0", "f1", delta=33333)]
    if case == "different-event":
        return [declare(s), declare(t), stamp("f0",s), stamp("f1",t,flags=MONO|SOE,event="SOE"),
                comparison("f0","f1",why="EVENT_MISMATCH")]
    if case == "different-domain":
        return [declare(s), declare(t,B), stamp("f0",s), stamp("f1",t,age=None),
                comparison("f0","f1",why="CLOCK_SCOPE")]
    if case == "unknown":
        return [declare(s), stamp("f0",s,raw=(0,0),flags=0,clock="UNKNOWN",age=None)]
    if case == "reserved":
        return [declare(s), stamp("f0",s,flags=MONO|0x20000,event="RESERVED",age=None)]
    if case == "generation":
        new = ("cap", 8)
        return [declare(s), declare(new), stamp("f0",s),
                stamp("f1",new,raw=(2,33333),age=13667,dq=2047000),
                comparison("f0","f1",why="STREAM_SCOPE")]
    out, dst = ("output",7), ("capture",7)
    events = [declare(out,None,"m2m-output"), declare(dst,None,"m2m-capture")]
    events += [action("output", id=name, scope=out, raw_stamp=(0,7000), flags=COPY)
               for name in ("o0","o1")]
    events += [action("edge", child="f0", parent="o1", scope=dst),
               action("edge", child="f1", parent="o1", scope=dst),
               stamp("f0",dst,raw=(0,7000),flags=COPY,clock="COPY",age=None,parent="o1"),
               stamp("f1",dst,raw=(0,7000),flags=COPY,clock="COPY",age=None,parent="o1",seq=1,dq=2050000),
               comparison("f0","f1",why="COPY_NOT_CLOCK")]
    return events


def compare(a,b):
    problem = None
    if "COPY" in (a["clock"], b["clock"]):
        problem = "COPY_NOT_CLOCK"
    elif a["domain"] is None or b["domain"] is None or "RESERVED" in (a["event"],b["event"]):
        problem = "UNRESOLVED"
    elif a["domain"] != b["domain"]:
        problem = "CLOCK_SCOPE"
    elif a["event"] != b["event"]:
        problem = "EVENT_MISMATCH"
    elif a["scope"] != b["scope"]:
        problem = "STREAM_SCOPE"
    if problem is not None:
        return {"delta_us":None,"reason":problem}
    delta = b["stamp_us"]-a["stamp_us"]
    check(delta >= 0, "pair-order")
    return {"delta_us":delta,"reason":None}


def audit(case, events):
    streams, output, edges, accepted, seen = {}, {}, {}, {}, {}
    frames, trace = [], []
    state, pair = "START", None
    for step, e in enumerate(events):
        before, op = state, e["action"]
        scope = e.get("scope")
        if op == "declare":
            check(scope not in streams and e["role"] in
                  ("capture","mplane","m2m-capture","m2m-output"), "stream")
            streams[scope] = (e["role"],e["domain"])
            state = "DECLARED"
        elif op == "absent":
            check(scope in streams and e["packet"] is None, "absent-packet")
            frames.append({"step":step,"scope":scope,"kind":"not_observed","raw_stamp":None,
                           "stamp_us":None,"flags":None,"index":None,"sequence":None,"age_us":None,
                           "domain":None,"parent":None,"event":None,"clock":None})
            state = "DQ_NO_FRAME"
        elif op == "output":
            check(scope in streams and streams[scope][0]=="m2m-output" and e["id"] not in output,
                  "output-scope")
            clock,event = flags_of(e["flags"])
            check(clock=="COPY" and event=="EOF", "output-flags")
            output[e["id"]] = {"scope":scope, "stamp_us":time_us(e["raw_stamp"]),
                               "event":event,"flags":e["flags"],"domain":"media-label"}
            state = "OUTPUT_RECORDED"
        elif op == "edge":
            p = output.get(e["parent"])
            check(p is not None and scope in streams and streams[scope][0]=="m2m-capture"
                  and p["scope"][1]==scope[1] and e["child"] not in edges, "edge-scope")
            edges[e["child"]] = (scope,e["parent"])
            state = "EDGE_RECORDED"
        elif op == "frame":
            check(scope in streams and e["id"] not in accepted and
                  streams[scope][0]!="m2m-output", "frame-scope")
            role, candidate = streams[scope]
            raw_stamp = time_us(e["raw_stamp"])
            clock,event = flags_of(e["flags"])
            check(event!="SOE" or role=="capture", "event-type")
            check(e["clock"]==clock, "clock-claim")
            check(e["event"]==event, "event-claim")
            domain = age = parent = None
            if clock=="COPY":
                ident = e["id"]
                check(role=="m2m-capture" and ident in edges and edges[ident][0]==scope, "copy-edge")
                parent = edges[ident][1]
                check(e["parent"]==parent, "copy-parent")
                p = output[parent]
                check(p["stamp_us"]==raw_stamp and p["event"]==event, "copy-stamp")
                domain,state = p["domain"],"COPY_LINKED"
            else:
                check(e["parent"] is None, "direct-parent")
                check(seen.setdefault(scope,(clock,event)) == (clock,event), "flags-change")
                domain = candidate if clock=="MONOTONIC" else None
                if domain is not None and event!="RESERVED" and domain==e["dq_domain"]:
                    age = e["dq_us"]-raw_stamp
                    check(age >= 0, "age-order")
                state = "DIRECT_KNOWN" if domain is not None and event!="RESERVED" else "STAMP_UNRESOLVED"
            check(e["age"]==age, "age-claim")
            frame = {k:e[k] for k in ("id","scope","raw_stamp","flags","index","sequence","dq_us","dq_domain")}
            frame.update(step=step, kind="observed", stamp_us=raw_stamp, event=event,
                         clock=clock, domain=domain, age_us=age, parent=parent)
            accepted[e["id"]] = frame
            frames.append(frame)
        elif op == "pair":
            a,b = (accepted[k] for k in (e["left"],e["right"]))
            pair = compare(a,b)
            check(e["expect"]==pair, "pair-claim")
            state = "PAIR_PROVEN" if pair["reason"] is None else "PAIR_WITHHELD"
        else:
            raise ValueError("unknown-action")
        trace.append(dict(step=step, action=op, scope=scope, before=before, after=state))
    return {"case":case,"trace":trace,"frames":frames,"pair":pair,"output":output,
            "edges":edges,"raw_steps":events}


def altered(name):
    case = {"all-zero-is-empty":"unknown","unknown-as-mono":"unknown",
            "mixed-event-delta":"different-event","mixed-domain-delta":"different-domain",
            "copy-timestamp-mismatch":"copied","copy-no-edge":"copied","copy-wrong-edge":"copied",
            "copy-as-age":"copied","old-generation-delta":"generation","reserved-as-eof":"reserved",
            "wrong-api-soe":"different-event"}.get(name,"stable")
    e = copy.deepcopy(fixtures(case))
    if name == "erase-zero-eof":
        e[2]["event"] = "UNKNOWN"
    elif name == "all-zero-is-empty":
        e[1] = action("absent", scope=e[1]["scope"], packet=e[1])
    elif name == "unknown-as-mono":
        e[1]["clock"] = "MONOTONIC"
    elif name in ("mixed-event-delta","mixed-domain-delta","old-generation-delta"):
        e[-1]["expect"] = {"delta_us":33333 if name=="old-generation-delta" else 0,"reason":None}
    elif name == "copy-timestamp-mismatch":
        e[6]["raw_stamp"] = (0,7001)
    elif name == "copy-no-edge":
        e.pop(4)
    elif name == "copy-wrong-edge":
        e[6]["parent"] = "o0"
    elif name == "copy-as-age":
        e[6]["age"] = 2010000-7000
    elif name == "within-stream-flip":
        e[3].update(flags=MONO|SOE,event="SOE")
    elif name == "bad-timeval":
        e[2]["raw_stamp"] = (2,1_000_000)
    elif name == "reserved-as-eof":
        e[1]["event"] = "EOF"
    elif name == "negative-age":
        e[2]["dq_us"] = 1999999
    elif name == "wrong-api-soe":
        e[1]["role"] = "mplane"
    return case,e


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    opt = parser.add_mutually_exclusive_group()
    opt.add_argument("--evidence", action="store_true")
    opt.add_argument("--reject", choices=REJECT)
    args = parser.parse_args()
    if args.reject:
        code,reason = REJECT[args.reject]
        try:
            audit(*altered(args.reject))
        except ValueError as exc:
            check(str(exc)==reason, "unexpected-rejection:" + str(exc))
            print("REJECT",args.reject)
            return code
        raise ValueError("unexpected-acceptance")
    runs = [audit(case, fixtures(case)) for case in CASES]
    if args.evidence:
        print(json.dumps({"schema":"offline-v4l2-timestamp-origin-v1","runs":runs},
                         sort_keys=True, indent=2))
    else:
        for r in runs:
            marks = [z for z in r["frames"] if z["kind"]=="observed"]
            ages = ",".join("-" if z["age_us"] is None else str(z["age_us"]) for z in marks)
            p = r["pair"]
            answer = "-" if p is None else p["reason"] if p["reason"] else p["delta_us"]
            print(f"PASS {r['case']} observations={len(marks)} ages={ages} pair={answer}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
