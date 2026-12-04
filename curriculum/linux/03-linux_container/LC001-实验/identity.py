"""Offline Linux PID evidence lab. No third-party dependencies."""
import json
import os
import select
import subprocess
import sys
from pathlib import Path


def stat_record(raw):
    left, right = raw.index("("), raw.rindex(")")
    tail = raw[right + 1:].split()  # tail[0] is field 3
    if len(tail) < 20:
        raise ValueError("truncated stat")
    return dict(pid=int(raw[:left]), name=raw[left+1:right], state=tail[0],
                ppid=int(tail[1]), ticks=int(tail[19]))


def snapshot(pid):
    base = Path("/proc") / str(pid)
    record = stat_record((base / "stat").read_bytes().decode(errors="replace"))
    lines = (base / "status").read_text(errors="replace").splitlines()
    record["nspid"] = next(([int(v) for v in l.split()[1:]] for l in lines
                             if l.startswith("NSpid:")), None)
    ns = (base / "ns/pid").stat()
    record.update(namespace=[ns.st_dev, ns.st_ino],
                  boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip())
    return record


def compare(a, b):
    keys = ("pid", "ticks", "namespace", "boot")
    if any(a.get(k) is None or b.get(k) is None for k in keys):
        return "unknown"
    return "compatible" if all(a[k] == b[k] for k in keys) else "different-key"


def synthetic_views(child, parent):
    return {"source": "synthetic inner coordinates; NOT observed",
            "outer": {"child": child, "parent": parent},
            "inner": {"child": 2, "parent": 1}}


def child():
    print(json.dumps(snapshot("self")), flush=True)
    if input() != "INITIALIZE": return 3
    if sum(range(10)) != 45: return 4
    print("READY sum=45", flush=True)
    return 0 if input() == "STOP" else 5


def line(p):
    if not select.select([p.stdout], [], [], 5)[0]:
        raise TimeoutError("child pipe did not become readable")
    data = p.stdout.readline()
    if not data: raise RuntimeError("child closed pipe before expected record")
    return data.decode().strip()


def command(p, msg):
    p.stdin.write(msg.encode() + b"\n")
    p.stdin.flush()


def run():
    p = subprocess.Popen([sys.executable, __file__, "--child"],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
    fd = None
    try:
        own = json.loads(line(p)); outside = snapshot(p.pid)
        if own["ppid"] != os.getpid() or compare(own, outside) != "compatible":
            raise RuntimeError("procfs/view mismatch; cannot attest snapshot")
        opt = {"supported": False}
        if hasattr(os, "pidfd_open"):
            try: fd = os.pidfd_open(p.pid)
            except OSError as e: opt["errno"] = e.errno
        if fd is not None:
            watch = select.poll()
            watch.register(fd, select.POLLIN)
            opt.update(supported=True, readable_before=bool(watch.poll(0)))
        command(p, "INITIALIZE")
        ready = line(p)
        if ready != "READY sum=45": raise RuntimeError("unexpected readiness")
        command(p, "STOP")
        rc = p.wait(timeout=5)
        if fd is not None: opt["readable_after"] = bool(watch.poll(1000))
        replay = {**own, "ticks": own["ticks"] + 50}
        return dict(parent_pid=os.getpid(), child_self=own, parent_observed=outside,
                    lifecycle=["observed_before_init", ready, f"wait={rc}"],
                    pidfd=opt, reuse_example=compare(own, replay),
                    no_provenance=compare(own, {"name": own["name"]}),
                    teaching_views=synthetic_views(own["pid"], own["ppid"]))
    finally:
        p.stdin.close()
        if p.poll() is None:
            try: p.wait(timeout=1)
            except subprocess.TimeoutExpired:
                p.kill(); p.wait(timeout=5)
        p.stdout.close()
        if fd is not None: os.close(fd)


if __name__ == "__main__":
    if sys.argv[1:] == ["--child"]: sys.exit(child())
    print(json.dumps(run(), ensure_ascii=False, indent=2))
