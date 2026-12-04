"""Closed paper-only handoff audit; never invokes tools or devices."""
from dataclasses import dataclass, fields

LESSONS = ("BD095","BD096","BD097","BD098","BD099")
SCOPE = "paper-capstone"

@dataclass(frozen=True)
class Receipt:
    scope: str
    lesson: str
    digest_check: str
    normal: str
    optimized: str

@dataclass(frozen=True)
class Report:
    overall: str
    rows: tuple
    target_hardware: str
    power_authority: str

def assess(records):
    if type(records) is not tuple:
        raise ValueError("immutable fictitious receipts required")
    known = {}
    for row in records:
        if (type(row) is not Receipt or any(type(getattr(row,f.name)) is not str for f in fields(Receipt))
                or row.scope != SCOPE or row.lesson not in LESSONS or row.lesson in known
                or row.digest_check not in ("verified","different","missing")
                or row.normal not in ("pass","fail","not_run")
                or row.optimized not in ("pass","fail","not_run")):
            raise ValueError("invalid, repeated or mixed-scope receipt")
        if row.digest_check != "verified" and (row.normal,row.optimized) != ("not_run","not_run"):
            raise ValueError("execution evidence inadmissible without matching approved identity")
        known[row.lesson] = row
    results = []
    for lesson in LESSONS:
        r = known.get(lesson,Receipt(SCOPE,lesson,"missing","not_run","not_run"))
        if r.digest_check == "different":
            level = "identity_blocker"
        elif "fail" in (r.normal,r.optimized):
            level = "replay_blocker"
        elif r.digest_check != "verified" or "not_run" in (r.normal,r.optimized):
            level = "incomplete"
        else:
            level = "two_modes_passed"
        results.append((lesson,level,r.digest_check,r.normal,r.optimized))
    if any(row[1] in ("identity_blocker","replay_blocker") for row in results):
        overall = "blocked"
    elif any(row[1] == "incomplete" for row in results):
        overall = "await_evidence"
    else:
        overall = "paper_handoff_review"
    return Report(overall,tuple(results),"not_tested","not_authorized")
