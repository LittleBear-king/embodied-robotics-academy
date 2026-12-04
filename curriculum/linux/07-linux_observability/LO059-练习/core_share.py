"""In-memory fictional rates and locations, not hardware measurement."""
import argparse
from itertools import product

WORK = 12
FRAMES = {
    "quiet": ("alone",)*6,
    "sibling": ("sibling",)*4 + ("alone",)*4,
    "remote": ("remote",)*4 + ("alone",)*2,
    "queue": ("ready",)*2 + ("alone",)*6,
}
RATES = {"alone": 2, "remote": 2, "sibling": 1, "ready": 0}


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def complete(work, slots):
    done = 0
    for i, tag in enumerate(slots, 1):
        done += RATES[tag]
        if done >= work:
            return i
    return None


def summarize(name):
    slots = FRAMES[name]
    end = complete(WORK, slots)
    require(end == len(slots))
    queue = slots.count("ready")
    return end, queue, end-queue, slots.count("sibling"), slots.count("remote")


def run():
    require([summarize(n) for n in FRAMES] == [
        (6, 0, 6, 0, 0), (8, 0, 8, 4, 0),
        (6, 0, 6, 0, 4), (8, 2, 6, 0, 0),
    ])
    require(complete(12, FRAMES["sibling"][:-1]) is None)
    require(complete(13, FRAMES["quiet"]) is None)
    # Four definite solo, two definite sibling, two unknown topology/activity.
    possibilities = {4*2 + 2*1 + sum(rs) for rs in product((1, 2), repeat=2)}
    require(possibilities == {12, 13, 14})
    tested = 0
    for tags in product(RATES, repeat=5):
        tokens = [step for step, tag in enumerate(tags, 1) for _ in range(RATES[tag])]
        for work in range(1, 12):
            expected = tokens[work-1] if len(tokens) >= work else None
            require(complete(work, tags) == expected)
            tested += 1
    require(tested == 11264)
    return "LO059 offline: response 6/8/6/8; ready 0/0/0/2; execution 6/8/6/6; sibling 0/4/0/0; uncertain progress [12,14]; grid=11264"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    print(run())
