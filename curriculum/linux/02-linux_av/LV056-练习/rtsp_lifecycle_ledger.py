#!/usr/bin/env python3
"""Local paper RTSP lifecycle; only synthetic records, no protocol I/O."""
import argparse
from itertools import product
import json
import sys
from typing import NamedTuple


class Reject(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Reject(reason)


class Slot(NamedTuple):
    sid: str
    run: int
    track: str
    name: str
    plan: int
    tx: object
    rx: object
    usable: object
    due: int
    coverage: bool


MEDIA = (
    Slot("S1", 1, "A", "a0", 9, 9, 11, 12, 14, True),
    Slot("S1", 1, "A", "a1", 12, None, None, None, 16, True),
    Slot("S1", 1, "A", "a2", 15, 15, 17, 18, 18, True),
    Slot("S1", 1, "V", "v0", 10, 10, 12, 16, 15, True),
    Slot("S1", 1, "V", "v1", 14, 14, None, None, 19, True),
    Slot("S1", 1, "V", "v2", 15, 15, None, None, 20, False),
    Slot("S1", 1, "V", "old", 17, 17, 21, None, 22, True),
    Slot("S1", 2, "A", "a3", 26, 26, 27, 29, 29, True),
    Slot("S1", 2, "A", "orphan", 30, 30, 33, None, 34, True),
    Slot("S2", 1, "A", "a0", 42, 42, 43, 44, 44, True),
)


class Server:
    def __init__(self):
        self.now = -1
        self.conn = None
        self.sid = None
        self.state = "Init"
        self.tracks = set()
        self.expiry = None
        self.run = 0
        self.windows = []
        self.releases = []
        self.requests = {}
        self.replies = {}
        self.visible = {}

    def advance(self, tick):
        require(tick >= self.now, "nonmonotone_fixture")
        if self.expiry is not None and self.expiry <= tick:
            self.close_session(self.expiry, "timeout")
        self.now = tick

    def connect(self, tick, conn):
        self.advance(tick)
        self.conn = conn

    def stop_window(self, tick):
        if self.state == "Play":
            self.windows[-1][3] = tick

    def close_session(self, tick, reason):
        self.stop_window(tick)
        self.releases.append([tick, self.sid, reason, len(self.tracks)])
        self.sid, self.expiry = None, None
        self.state = "Init"
        self.tracks.clear()

    def send(self, tick, key, method, sid=None, track=None, budget=8):
        self.advance(tick)
        require(key[0] == self.conn and key not in self.requests, "fixture_request_key")
        self.requests[key] = (method, sid, track, tick + budget)

    def commit(self, tick, key):
        self.advance(tick)
        require(key not in self.replies, "duplicate_server_commit")
        method, sid, track, _ = self.requests[key]
        if method == "DESCRIBE":
            answer = "ok"
        elif method == "SETUP" and self.sid is None and sid is None:
            self.sid = "S" + str(len(self.releases) + 1)
            self.state, self.run = "Ready", 0
            self.tracks.add(track)
            self.expiry = tick + 12
            answer = "ok"
        elif sid is None or sid != self.sid:
            answer = "454"
        elif method == "SETUP" and self.state == "Ready":
            self.tracks.add(track)
            self.expiry = tick + 12
            answer = "ok"
        elif method == "PLAY" and self.state == "Ready":
            self.state = "Play"
            self.run += 1
            self.windows.append([self.sid, self.run, tick, None])
            self.expiry = tick + 12
            answer = "ok"
        elif method == "PAUSE" and self.state == "Play":
            self.stop_window(tick)
            self.state = "Ready"
            self.expiry = tick + 12
            answer = "ok"
        elif method == "KEEP":
            self.expiry = tick + 12
            answer = "ok"
        elif method == "TEARDOWN":
            self.close_session(tick, "teardown")
            answer = "ok"
        else:
            answer = "state_not_in_model"
        self.replies[key] = answer
        return answer

    def receive(self, tick, expected, observed):
        self.advance(tick)
        require(observed == expected and observed[0] == self.conn
                and observed in self.replies, "response_transaction_mismatch")
        self.visible[expected] = (tick, self.replies[observed])

    def view(self, key, at):
        deadline = self.requests[key][3]
        received = self.visible.get(key)
        if received is not None and received[0] <= at:
            return received[1]
        return "pending" if at < deadline else "unknown"

    def exchange(self, send, commit, receive, key, method, sid=None, track=None):
        self.send(send, key, method, sid, track)
        self.commit(commit, key)
        self.receive(receive, key, key)

    def cut(self):
        return [self.now, self.conn, self.state, self.sid, sorted(self.tracks), self.expiry]


def fixture(ending=None):
    s = Server()
    cuts = []
    s.connect(0, "c1")
    s.exchange(0, 1, 2, ("c1", 1), "DESCRIBE")
    cuts.append(s.cut())
    s.exchange(3, 4, 4, ("c1", 2), "SETUP", track="A")
    s.exchange(5, 5, 6, ("c1", 3), "SETUP", "S1", "V")
    cuts.append(s.cut())
    s.send(7, ("c1", 4), "PLAY", "S1")
    s.commit(8, ("c1", 4))
    cuts.append(s.cut())
    s.receive(13, ("c1", 4), ("c1", 4))
    s.send(17, ("c1", 5), "PAUSE", "S1")
    s.commit(18, ("c1", 5))
    cuts.append(s.cut())
    s.receive(20, ("c1", 5), ("c1", 5))
    s.connect(22, None)
    cuts.append(s.cut())
    s.connect(23, "c2")
    cuts.append(s.cut())
    s.send(24, ("c2", 1), "PLAY", "S1")
    s.commit(25, ("c2", 1))
    cuts.append(s.cut())
    s.receive(26, ("c2", 1), ("c2", 1))
    s.send(30, ("c2", 2), "TEARDOWN", "S1", budget=3)
    if ending == "uncommitted":
        s.advance(33)
        return s, cuts
    s.commit(31, ("c2", 2))
    if ending == "committed":
        s.advance(33)
        return s, cuts
    cuts.append(s.cut())
    s.exchange(34, 35, 36, ("c2", 3), "PLAY", "S1")
    s.send(37, ("c2", 4), "SETUP", track="A")
    s.commit(38, ("c2", 4))
    cuts.append(s.cut())
    s.receive(39, ("c2", 4), ("c2", 4))
    s.send(40, ("c2", 5), "PLAY", "S2")
    s.commit(41, ("c2", 5))
    cuts.append(s.cut())
    s.receive(42, ("c2", 5), ("c2", 5))
    s.exchange(46, 47, 48, ("c2", 6), "KEEP", "S2")
    s.advance(53)
    cuts.append(s.cut())
    s.advance(59)
    cuts.append(s.cut())
    return s, cuts


def media_key(p):
    return f"{p.sid}:{p.run}:{p.track}:{p.name}"


def media_status(p, cap, windows):
    if cap < p.due:
        return "pending"
    if p.tx is None:
        return "source_not_emitted"
    if p.tx > p.due:
        return "source_after_due"
    start, end = windows[p.sid, p.run]
    if not start <= p.tx < end:
        return "not_scheduled_to_send"
    if p.rx is None or p.rx > cap:
        return "missing_at_ingress_boundary" if p.coverage else "ingress_unknown"
    if not start <= p.rx < end:
        return "stale_window"
    if p.rx > p.due:
        return "arrived_late"
    if p.usable is None or p.usable > p.due:
        return "not_usable_by_due"
    return "timely"


def index_windows(server):
    return {(sid, run): (start, stop) for sid, run, start, stop in server.windows}


def independent_grid():
    windows = {("test", 1): (2, 8)}
    permitted = set(range(2, 8))
    samples = (None, 2, 4, 6, 7, 8, 9, 10)
    count = 0
    for t, r, u, d, h, c in product((None, 1, 2, 6, 7, 8, 9), samples,
                                      samples, (4, 7, 8, 10), (4, 8, 10), (0, 1)):
        if r is not None and (t is None or r < t):
            continue
        if u is not None and (r is None or u < r):
            continue
        past_due = d in range(h + 1)
        reported_send = t in range(d + 1)
        eligible_send = reported_send and t in permitted
        seen = r in range(h + 1)
        scoped_receipt = seen and r in permitted
        receipt_in_time = scoped_receipt and r in range(d + 1)
        output_by_due = u in range(d + 1)
        claims = {
            "pending": not past_due,
            "source_not_emitted": past_due and t is None,
            "source_after_due": past_due and t is not None and not reported_send,
            "not_scheduled_to_send": past_due and reported_send and not eligible_send,
            "missing_at_ingress_boundary": past_due and eligible_send and not seen and c,
            "ingress_unknown": past_due and eligible_send and not seen and not c,
            "stale_window": past_due and eligible_send and seen and not scoped_receipt,
            "arrived_late": past_due and eligible_send and scoped_receipt and not receipt_in_time,
            "not_usable_by_due": past_due and eligible_send and receipt_in_time and not output_by_due,
            "timely": past_due and eligible_send and receipt_in_time and output_by_due,
        }
        verdict = [name for name, matches in claims.items() if matches]
        p = Slot("test", 1, "T", "n", 0, t, r, u, d, bool(c))
        require(verdict == [media_status(p, h, windows)], "finite_boundary_oracle")
        count += 1
    return count


def teardown_views():
    return [[s.view(("c2", 2), 33), s.state, s.conn]
            for s, _ in map(fixture, ("committed", "uncommitted"))]


def evidence():
    machine, cuts = fixture()
    windows = index_windows(machine)
    return {
        "cuts": cuts, "windows": machine.windows, "releases": machine.releases,
        "ambiguous_teardown": teardown_views(),
        "control_cut": [machine.view(("c1", 4), 12), machine.view(("c1", 4), 13),
                        machine.view(("c2", 2), 33), machine.view(("c2", 3), 36)],
        "media": {media_key(p): media_status(p, 59, windows) for p in MEDIA},
        "early": [media_status(MEDIA[3], 14, windows), media_status(MEDIA[8], 29, windows)],
        "before_play_ack": [media_status(MEDIA[0], 14, windows), MEDIA[0].usable,
                            machine.visible[("c1", 4)][0]],
        "grid": independent_grid(),
    }


def counterexample(name):
    s, cuts = fixture()
    windows = index_windows(s)
    def status(index):
        return media_status(MEDIA[index], 59, windows)

    if name == "describe_allocates":
        require(cuts[0][3] is not None, "description_is_not_setup")
    elif name == "setup_implies_play":
        require(cuts[1][2] == "Play", "setup_does_not_start_delivery")
    elif name == "reply_cross_connection":
        s.receive(60, ("c2", 1), ("c1", 1))
    elif name == "require_ack_before_media":
        require(MEDIA[0].usable >= s.visible[("c1", 4)][0],
                "ack_visibility_not_send_boundary")
    elif name == "disconnect_teardown":
        require(cuts[4][3] is None, "connection_is_not_session")
    elif name == "carry_paused_packet":
        require(status(6) != "stale_window", "media_window_mismatch")
    elif name == "ingress_is_display":
        require(MEDIA[3].rx <= MEDIA[3].due and status(3) == "timely", "ingress_not_playout")
    elif name == "lose_unemitted":
        require(status(1) == "missing_at_ingress_boundary", "no_source_send")
    elif name == "lose_uncovered":
        require(status(5) == "missing_at_ingress_boundary", "missing_observation_coverage")
    elif name == "teardown_timeout_retained":
        closed, active = teardown_views()
        require(closed[0] != active[0] or closed[1] == active[1],
                "remote_release_not_known_to_client")
    elif name == "dedup_across_session":
        a, b = MEDIA[0], MEDIA[-1]
        small_key = lambda p: (p.run, p.track, p.name)
        require(small_key(a) != small_key(b) or media_key(a) == media_key(b),
                "media_generation_required")
    elif name == "idle_ignores_keepalive":
        require(cuts[10][2] == "Init", "use_current_expiry")
    elif name == "teardown_closes_connection":
        require(cuts[7][1] is None, "session_release_not_connection_close")
    elif name == "late_keepalive_revives":
        s.send(59, ("c2", 7), "KEEP", "S2")
        require(s.commit(60, ("c2", 7)) == "ok", "expired_session_does_not_resume")


CASES = {
    "describe_allocates": (241, "description_is_not_setup"),
    "setup_implies_play": (242, "setup_does_not_start_delivery"),
    "reply_cross_connection": (243, "response_transaction_mismatch"),
    "require_ack_before_media": (244, "ack_visibility_not_send_boundary"),
    "disconnect_teardown": (245, "connection_is_not_session"),
    "carry_paused_packet": (246, "media_window_mismatch"),
    "ingress_is_display": (247, "ingress_not_playout"),
    "lose_unemitted": (248, "no_source_send"),
    "lose_uncovered": (249, "missing_observation_coverage"),
    "teardown_timeout_retained": (250, "remote_release_not_known_to_client"),
    "dedup_across_session": (251, "media_generation_required"),
    "idle_ignores_keepalive": (252, "use_current_expiry"),
    "teardown_closes_connection": (253, "session_release_not_connection_close"),
    "late_keepalive_revives": (254, "expired_session_does_not_resume"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence", action="store_true")
    mode.add_argument("--reject", choices=CASES)
    args = parser.parse_args()
    if args.evidence:
        try:
            print(json.dumps(evidence(), sort_keys=True))
            return 0
        except Reject as error:
            print(f"UNVERIFIED: {error}", file=sys.stderr)
            return 70
    status, reason = CASES[args.reject]
    try:
        counterexample(args.reject)
    except Reject as error:
        if str(error) == reason:
            print(f"{args.reject}: {reason}", file=sys.stderr)
            return status
        print(f"UNVERIFIED: {error}", file=sys.stderr)
        return 70
    print(f"UNVERIFIED: {args.reject} was not rejected", file=sys.stderr)
    return 70


if __name__ == "__main__":
    sys.exit(main())
