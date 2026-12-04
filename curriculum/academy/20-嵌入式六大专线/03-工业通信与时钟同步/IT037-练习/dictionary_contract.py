"""Immutable synthetic snapshots only. No storage, control outputs, or interface access."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q


@dataclass(frozen=True)
class Rule:
    domain: str
    unit: str
    ratio: Q
    minimum: Q
    maximum: Q


DIRECTORY = {
    "jade": {
        "curve_floor": Rule("cal", "grain", Q(1, 4), Q(-4), Q(4)),
        "curve_factor": Rule("cal", "ratio", Q(1, 16), Q(1, 2), Q(2)),
        "run_observation": Rule("run", "grain", Q(1, 2), Q(-8), Q(8)),
        "run_overlay_view": Rule("run", "grain", Q(1, 4), Q(-4), Q(4)),
    },
    "blue": {
        "curve_floor": Rule("cal", "grain", Q(1, 8), Q(-4), Q(4)),
        "curve_factor": Rule("cal", "ratio", Q(1, 16), Q(1, 2), Q(2)),
        "run_observation": Rule("run", "grain", Q(1, 4), Q(-8), Q(8)),
        "run_overlay_view": Rule("run", "grain", Q(1, 4), Q(-4), Q(4)),
    },
}


@dataclass(frozen=True)
class Cell:
    label: str
    unit: str
    raw: int


def decode(dictionary, expected_domain, cell):
    if dictionary not in DIRECTORY:
        return "dictionary_unknown", None
    rule = DIRECTORY[dictionary].get(cell.label)
    if rule is None:
        return "field_unknown", None
    if rule.domain != expected_domain:
        return "cross_domain", None
    if rule.unit != cell.unit:
        return "unit_mismatch", None
    if type(cell.raw) is not int:
        return "raw_not_integer", None
    value = cell.raw * rule.ratio
    if not rule.minimum <= value <= rule.maximum:
        return "out_of_range", None
    return "value_ok", value


@dataclass(frozen=True)
class Scope:
    node: str = "sim-board-a"
    boot: str = "boot-b"
    dictionary: str = "jade"
    active_cal: str = "cal-amber"
    run: str = "run-1"


@dataclass(frozen=True)
class View:
    scope: Scope = Scope()
    effective_from: int = 10
    calibration: tuple = (("curve_factor", Q(1)), ("curve_floor", Q(1)))


@dataclass(frozen=True)
class Draft:
    based_on: Scope
    candidate_cal: str
    cells: tuple
    author_kind: str = "calibration_review"


def stage(view, draft):
    if draft.based_on != view.scope:
        return "stale_or_wrong_base", ()
    if draft.based_on.dictionary not in DIRECTORY:
        return "dictionary_unknown", ()
    if draft.author_kind != "calibration_review":
        return "wrong_submission_role", ()
    if not draft.candidate_cal or draft.candidate_cal == view.scope.active_cal:
        return "new_cal_identity_needed", ()
    names = [cell.label for cell in draft.cells]
    if len(set(names)) != len(names):
        return "duplicate_field", ()
    new_values = {}
    for cell in draft.cells:
        status, value = decode(view.scope.dictionary, "cal", cell)
        if status != "value_ok":
            return status, ()
        new_values[cell.label] = value
    required = {key for key, rule in DIRECTORY[view.scope.dictionary].items()
                if rule.domain == "cal"}
    if set(new_values) != required:
        return "incomplete_calibration_group", ()
    return "staged_only", tuple(sorted(new_values.items()))


def activate(view, draft, *, reviewed, boundary, next_run):
    status, values = stage(view, draft)
    if status != "staged_only":
        return status, view
    if reviewed is not True:
        return "approval_missing", view
    if type(boundary) is not int or boundary <= view.effective_from:
        return "boundary_unproved", view
    if not next_run or next_run == view.scope.run:
        return "distinct_run_needed", view
    new_scope = replace(view.scope, active_cal=draft.candidate_cal, run=next_run)
    return "new_paper_view", View(new_scope, boundary, values)


@dataclass(frozen=True)
class Reading:
    scope: Scope
    tick: int
    cell: Cell
    source_kind: str = "runtime_observation"


def observe(view, reading):
    if reading.source_kind != "runtime_observation":
        return "wrong_observation_role", None
    for field in ("node", "boot", "dictionary", "active_cal", "run"):
        got = getattr(reading.scope, field)
        if not got:
            return "unproved_" + field, None
        if got != getattr(view.scope, field):
            return "different_" + field, None
    if type(reading.tick) is not int or reading.tick < view.effective_from:
        return "outside_view_window", None
    return decode(view.scope.dictionary, "run", reading.cell)


def check():
    view = View()
    floor = Cell("curve_floor", "grain", 8)
    factor = Cell("curve_factor", "ratio", 24)
    run = Cell("run_observation", "grain", 6)
    scratch = Cell("run_overlay_view", "grain", 8)
    draft = Draft(view.scope, "cal-olive", (floor, factor))
    frame = Reading(view.scope, 11, run)
    state, new = activate(view, draft, reviewed=True, boundary=20, next_run="run-2")
    checks = [
        (decode("jade", "cal", floor), ("value_ok", Q(2))),
        (decode("blue", "cal", floor), ("value_ok", Q(1))),
        (decode("jade", "run", run), ("value_ok", Q(3))),
        (decode("blue", "run", run), ("value_ok", Q(3, 2))),
        (decode("blue", "run", replace(run, raw=-32)), ("value_ok", Q(-8))),
        (decode("blue", "run", replace(run, raw=33)), ("out_of_range", None)),
        (decode("jade", "run", replace(run, raw=True)), ("raw_not_integer", None)),
        (decode("missing", "cal", floor), ("dictionary_unknown", None)),
        (decode("jade", "cal", replace(floor, unit="other")), ("unit_mismatch", None)),
        (decode("jade", "cal", replace(floor, label="missing")), ("field_unknown", None)),
        (stage(view, draft), ("staged_only", (("curve_factor", Q(3, 2)), ("curve_floor", Q(2))))),
        (view.calibration, (("curve_factor", Q(1)), ("curve_floor", Q(1)))),
        (stage(view, replace(draft, author_kind="runtime_observation"))[0], "wrong_submission_role"),
        (stage(view, replace(draft, cells=(floor, scratch)))[0], "cross_domain"),
        (stage(view, replace(draft, cells=(scratch,)))[0], "cross_domain"),
        (stage(view, replace(draft, cells=(floor,)))[0], "incomplete_calibration_group"),
        (stage(view, replace(draft, cells=(floor, floor, factor)))[0], "duplicate_field"),
        (stage(view, replace(draft, based_on=replace(view.scope, dictionary="blue")))[0],
         "stale_or_wrong_base"),
        (stage(view, replace(draft, candidate_cal=view.scope.active_cal))[0], "new_cal_identity_needed"),
        (activate(view, draft, reviewed=None, boundary=20, next_run="run-2"), ("approval_missing", view)),
        (activate(view, draft, reviewed=True, boundary=10, next_run="run-2"), ("boundary_unproved", view)),
        (activate(view, draft, reviewed=True, boundary=20, next_run="run-1"), ("distinct_run_needed", view)),
        (state, "new_paper_view"),
        (new.scope, replace(view.scope, active_cal="cal-olive", run="run-2")),
        (new.calibration, (("curve_factor", Q(3, 2)), ("curve_floor", Q(2)))),
        (stage(new, draft)[0], "stale_or_wrong_base"),
        (observe(view, frame), ("value_ok", Q(3))),
        (observe(view, replace(frame, cell=scratch)), ("value_ok", Q(2))),
        (observe(view, replace(frame, cell=floor)), ("cross_domain", None)),
        (observe(view, replace(frame, source_kind="calibration_review")), ("wrong_observation_role", None)),
        (observe(new, frame), ("different_active_cal", None)),
        (observe(new, replace(frame, scope=new.scope, tick=19)), ("outside_view_window", None)),
        (observe(new, replace(frame, scope=new.scope, tick=20)), ("value_ok", Q(3))),
    ]
    for field in ("node", "boot", "dictionary", "active_cal", "run"):
        checks.append((observe(view, replace(frame, scope=replace(frame.scope, **{field: "other"})))[0],
                       "different_" + field))
        checks.append((observe(view, replace(frame, scope=replace(frame.scope, **{field: ""})))[0],
                       "unproved_" + field))
    for n, (got, expected) in enumerate(checks, 1):
        assert got == expected, (n, got, expected)
    scenarios = 0
    from itertools import product
    for reviewed, boundary, run_id, cells in product(
        (True, False, None), (9, 10, 11, 20), ("", "run-1", "run-9"), (
            (floor, factor), (factor, floor), (floor,), (floor, scratch),
        ),
    ):
        decision, result = activate(view, replace(draft, cells=cells),
                                    reviewed=reviewed, boundary=boundary, next_run=run_id)
        changed = reviewed is True and boundary > 10 and run_id == "run-9" and len(cells) == 2 and scratch not in cells
        assert (decision == "new_paper_view") == changed
        assert (result is view) != changed
        assert view.scope.active_cal == "cal-amber"
        scenarios += 1
    print(f"PASS: {len(checks)} fixed checks and {scenarios} paper activation combinations")
    print("before/after scopes:", view.scope, new.scope)
    print("old observation against new view:", observe(new, frame))


if __name__ == "__main__":
    check()
