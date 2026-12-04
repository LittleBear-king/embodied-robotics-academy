from dataclasses import dataclass, replace
from itertools import pairwise
import unittest


@dataclass(frozen=True)
class Job:
    name: str
    release: int
    deadline: int
    cost: int
    kind: str = "snapshot"
    generation: str = "g1"


@dataclass(frozen=True)
class Entry:
    name: str
    decision: int
    start: int | None
    finish: int | None
    status: str
    commit: str


def replay(jobs, policy, *, generation="g1"):
    jobs = tuple(jobs)
    if (not jobs or not generation or policy not in ("catch","drop","latest")
            or len({j.name for j in jobs}) != len(jobs)
            or any(not j.name or not j.generation or j.kind not in ("snapshot","command")
                   or any(type(x) is not int for x in (j.release,j.deadline,j.cost))
                   or not 0 <= j.release <= j.deadline or j.cost <= 0 for j in jobs)
            or any(a.release >= b.release for a,b in pairwise(jobs))):
        raise ValueError("invalid workload")
    if policy == "latest" and any(j.kind != "snapshot" or j.generation != generation for j in jobs):
        raise ValueError("latest requires replaceable snapshots of one generation")
    queue = list(jobs)
    now = 0
    out = []
    while queue:
        now = max(now, queue[0].release)
        if policy == "latest":
            while len(queue)>1 and queue[1].release <= now:
                old = queue.pop(0)
                out.append(Entry(old.name,now,None,None,"superseded","none"))
        job=queue.pop(0)
        finish=now+job.cost
        if policy=="drop" and finish>job.deadline:
            out.append(Entry(job.name,now,None,None,"dropped","none"))
            continue
        late=finish>job.deadline
        commit=("blocked-generation" if job.generation!=generation else
                "blocked-expiry" if late else "published")
        out.append(Entry(job.name,now,now,finish,"late" if late else "on-time",commit))
        now=finish
    return out


JOBS=[Job(str(i),4*i,4*i+4,c) for i,c in enumerate((11,3,2,2,2,2))]


class Tests(unittest.TestCase):
    def test_baseline(self):
        want={
            "catch":([11,14,16,18,20,22], [0,1,2,3]),
            "drop":([None,7,10,14,18,22], []),
            "latest":([11,None,13,15,18,22],[0,2]),
        }
        for p,(ends,late) in want.items():
            rows=replay(JOBS,p)
            self.assertEqual([e.finish for e in rows],ends)
            self.assertEqual([int(e.name) for e in rows if e.status=="late"],late)

    def test_commands(self):
        cmds=[Job("old",0,2,3,"command"),Job("wrong",4,6,2,"command","old")]
        self.assertEqual([e.commit for e in replay(cmds,"catch")],
                         ["blocked-expiry","blocked-generation"])
        self.assertEqual(replay([Job("edge",0,2,2,"command")],"drop")[0].commit,"published")
        with self.assertRaises(ValueError):
            replay(cmds,"latest")

    def test_replacement_can_discard_feasible_work(self):
        jobs=[Job("first",0,6,6),Job("old",1,9,1),Job("new",4,9,1)]
        self.assertEqual([e.commit for e in replay(jobs,"drop")],["published"]*3)
        self.assertEqual([e.status for e in replay(jobs,"latest")],
                         ["on-time","superseded","on-time"])

    def test_guards(self):
        for rows in (JOBS[::-1],JOBS+[JOBS[0]],[replace(JOBS[0],cost=0)],
                     [replace(JOBS[0],deadline=-1)]):
            with self.assertRaises(ValueError):
                replay(rows,"catch")
        self.assertEqual(replay(JOBS,"latest")[1].status,"superseded")
        self.assertEqual(replay(JOBS,"drop")[0].status,"dropped")


if __name__=="__main__":
    unittest.main(verbosity=2)
