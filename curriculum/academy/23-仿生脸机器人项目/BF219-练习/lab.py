"""Entirely fictional scheduler replay; no audio, network, devices, or file mutation."""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Event:
    ms: int
    kind: str
    gen: int
    piece: str = ""
    window: tuple = ()
    pose: str = ""
    proof: str = ""


class Replay:
    def __init__(self):
        self.active = None
        self.fence = 0
        self.queued = {}
        self.presented = set()
        self.sent = set()
        self.admissions = []
        self.observations = []
        self.mouth = []
        self.ms = -1

    def step(self, e):
        if e.ms < self.ms or e.gen <= 0:
            raise ValueError("bad event time or generation")
        if e.kind not in ("select", "cancel", "offer", "audio_presented", "audio_stop", "mouth"):
            raise ValueError("unknown event")
        self.ms = e.ms  # synthetic processing order; external media times are not compared here
        if e.kind == "select":
            if self.active is not None or e.gen <= self.fence:
                return "selection_rejected"
            self.active = e.gen
            return "selected"
        if e.kind == "cancel":
            if self.active != e.gen:
                return "cancel_not_active"
            self.fence = e.gen
            self.active = None
            self.queued.clear()
            self.presented.clear()
            self.sent.clear()
            return "fence_closed"
        if e.kind in ("audio_presented", "audio_stop"):
            self.observations.append((e.ms, e.gen, e.piece, e.kind, e.proof))
            if e.kind == "audio_stop":
                return "stop_observation_only"
        if e.gen <= self.fence or e.gen != self.active:
            return "not_current"
        if not e.piece:
            raise ValueError("blank piece key")
        if e.kind == "offer":
            if len(e.window) != 2 or not 0 <= e.window[0] < e.window[1] or not e.pose:
                raise ValueError("invalid offer")
            if e.ms >= e.window[1]:
                return "expired"
            value = (e.window, e.pose)
            prior = self.queued.get(e.piece)
            if prior is not None:
                return "duplicate" if prior == value else "conflicting_duplicate"
            self.queued[e.piece] = value
            self.admissions.append((e.ms, e.gen, e.piece))
            return "queued"
        if e.piece not in self.queued:
            return "unaccepted_piece"
        (start, stop), pose = self.queued[e.piece]
        if not start <= e.ms < stop:
            return "outside_window"
        if e.kind == "audio_presented":
            if e.proof != "confirmed":
                return "presentation_unconfirmed"
            if e.piece in self.presented:
                return "presentation_duplicate"
            self.presented.add(e.piece)
            return "presentation_confirmed"
        if e.piece not in self.presented:
            return "waiting_for_presentation"
        if e.piece in self.sent:
            return "mouth_duplicate"
        self.sent.add(e.piece)
        self.mouth.append((e.ms, e.gen, e.piece, pose))
        return "mouth_committed"


TRACE = (
    Event(10, "select", 1),
    Event(11, "offer", 1, "piece-X", (12, 28), "old-seal"),
    Event(12, "mouth", 1, "piece-X"),
    Event(13, "audio_presented", 1, "piece-X", proof="confirmed"),
    Event(14, "mouth", 1, "piece-X"),
    Event(15, "offer", 1, "tail", (17, 28), "old-round"),
    Event(16, "cancel", 1),
    Event(17, "audio_presented", 1, "tail", proof="confirmed"),
    Event(17, "offer", 1, "tail", (17, 28), "old-round"),
    Event(17, "mouth", 1, "tail"),
    Event(18, "offer", 2, "piece-X", (19, 30), "new-open"),
    Event(19, "select", 2),
    Event(20, "offer", 2, "piece-X", (21, 30), "new-open"),
    Event(21, "offer", 2, "piece-X", (21, 30), "new-open"),
    Event(21, "offer", 2, "piece-X", (21, 30), "wrong-content"),
    Event(21, "audio_presented", 2, "piece-X", proof="estimate"),
    Event(22, "mouth", 2, "piece-X"),
    Event(22, "audio_stop", 1, proof="ack"),
    Event(23, "audio_presented", 1, "piece-X", proof="confirmed"),
    Event(23, "mouth", 2, "piece-X"),
    Event(24, "cancel", 1),
    Event(25, "audio_presented", 2, "piece-X", proof="confirmed"),
    Event(25, "audio_presented", 2, "piece-X", proof="confirmed"),
    Event(26, "mouth", 2, "piece-X"),
    Event(27, "mouth", 2, "piece-X"),
    Event(28, "offer", 2, "expired", (25, 28), "new-round"),
    Event(30, "mouth", 2, "piece-X"),
    Event(31, "select", 1),
)


def replay(trace):
    state = Replay()
    results = [state.step(e) for e in trace]
    return results, state


def audit():
    result, state = replay(TRACE)
    assert tuple(result) == (
        "selected", "queued", "waiting_for_presentation", "presentation_confirmed", "mouth_committed",
        "queued", "fence_closed", "not_current", "not_current", "not_current", "not_current",
        "selected", "queued", "duplicate", "conflicting_duplicate", "presentation_unconfirmed",
        "waiting_for_presentation", "stop_observation_only", "not_current",
        "waiting_for_presentation", "cancel_not_active",
        "presentation_confirmed", "presentation_duplicate", "mouth_committed", "mouth_duplicate",
        "expired", "outside_window", "selection_rejected")
    assert state.fence == 1 and state.active == 2
    assert state.admissions == [(11, 1, "piece-X"), (15, 1, "tail"), (20, 2, "piece-X")]
    assert state.mouth == [(14, 1, "piece-X", "old-seal"), (26, 2, "piece-X", "new-open")]
    assert (17, 1, "tail", "audio_presented", "confirmed") in state.observations
    assert (22, 1, "", "audio_stop", "ack") in state.observations
    assert replay(TRACE[:7] + (Event(16, "mouth", 1, "piece-X"),))[0][-1] == "not_current"
    after_cancel = replay(TRACE[:7])[1]
    assert (after_cancel.active, after_cancel.fence) == (None, 1)
    assert not (after_cancel.queued or after_cancel.presented or after_cancel.sent)
    assert after_cancel.mouth == [(14, 1, "piece-X", "old-seal")]
    assert replay(TRACE[:7] + (Event(17, "select", 1),))[0][-1] == "selection_rejected"
    assert replay(TRACE[:6] + (replace(TRACE[6], ms=15),))[1].active is None
    return result, state


if __name__ == "__main__":
    result, state = audit()
    print("FICTIONAL MEMORY REPLAY ONLY")
    for e, r in zip(TRACE, result):
        print(e.ms, e.kind, e.gen, e.piece, r, sep="\t")
    print("admissions:", state.admissions)
    print("independent observations:", state.observations)
    print("mouth commits:", state.mouth)
    print("checks passed")
