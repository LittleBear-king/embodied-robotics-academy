"""Offline synthetic episodes. No service, records, or real observations."""
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    eid: str
    subject: tuple
    family: str
    episode: int
    kind: str
    tick: int


def text_key(s):
    return type(s) is str and bool(s) and s == s.strip()


def nonnegative(x):
    return type(x) is int and x >= 0


def lane_key(subject, family):
    return (type(subject) is tuple and len(subject) == 3
            and text_key(subject[0]) and text_key(subject[1])
            and nonnegative(subject[2]) and text_key(family))


def summarize(events, covered_through, as_of, horizon):
    """Coverage values attest continuous qualified follow-up through a tick."""
    if not nonnegative(as_of) or not nonnegative(horizon) or not horizon:
        raise ValueError("invalid as-of or horizon")
    for key, end in covered_through.items():
        if (type(key) is not tuple or len(key) != 2 or not lane_key(*key)
                or not nonnegative(end) or end > as_of):
            raise ValueError("invalid follow-up coverage")
    raw, lanes, duplicates = {}, defaultdict(list), 0
    for event in events:
        if (not isinstance(event, Event) or not text_key(event.eid)
                or not lane_key(event.subject, event.family) or not nonnegative(event.episode)
                or not nonnegative(event.tick) or event.tick > as_of
                or event.kind not in ("open", "recover")):
            raise ValueError("invalid event")
        if event.eid in raw:
            if raw[event.eid] != event:
                raise ValueError("event ID conflict")
            duplicates += 1
            continue
        raw[event.eid] = event
        lanes[(event.subject, event.family)].append(event)

    answers = {}
    for lane, stream in lanes.items():
        pending, recovered, seen, previous_tick = None, [], set(), -1
        for event in sorted(stream, key=lambda x: x.tick):
            if event.tick <= previous_tick:
                raise ValueError("unresolved within-lane order")
            previous_tick = event.tick
            if event.kind == "open":
                if pending is not None or event.episode in seen:
                    raise ValueError("overlap or reuse of episode")
                if recovered and recovered[-1][2] is None:
                    closed_episode, when, _ = recovered[-1]
                    recovered[-1] = (closed_episode, when, event.tick)
                pending = event.episode
                seen.add(pending)
            else:
                if pending != event.episode:
                    raise ValueError("recovery missing matching open")
                recovered.append((pending, event.tick, None))
                pending = None
        for episode, when, later in recovered:
            deadline = when + horizon
            if later is not None and later <= deadline:
                state = "recurrence", later - when
            elif covered_through.get(lane, -1) >= deadline:
                state = "none_observed", None
            else:
                state = "unknown", None
            answers[(*lane, episode)] = state
    return answers, duplicates
