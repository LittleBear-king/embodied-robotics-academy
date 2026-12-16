"""Pure shape-envelope arithmetic, no allocation or backend."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    least: tuple
    preferred: tuple
    greatest: tuple
    budget: int


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def well_formed(profile):
    need(len(profile.least) == len(profile.preferred) == len(profile.greatest) == 2, "profile rank")
    need(all(type(x) is int and x > 0 for band in
             (profile.least, profile.preferred, profile.greatest) for x in band),
         "bad dimension")
    need(all(a <= b <= c for a, b, c in zip(profile.least, profile.preferred, profile.greatest)),
         "unordered profile")
    need(type(profile.budget) is int and profile.budget > 0, "invalid budget")
    need(profile.preferred[0] * profile.preferred[1] <= profile.budget, "preferred infeasible")


def decision(profile, shape):
    well_formed(profile)
    if len(shape) != 2 or any(type(x) is not int or x <= 0 for x in shape):
        return "invalid-shape"
    if any(not a <= x <= b for a, x, b in zip(profile.least, shape, profile.greatest)):
        return "outside-axis-range"
    if shape[0] * shape[1] > profile.budget:
        return "outside-coupled-budget"
    return "admitted-paper-only"


def feasible(profile):
    well_formed(profile)
    result = []
    for i in range(profile.least[0], profile.greatest[0] + 1):
        for j in range(profile.least[1], profile.greatest[1] + 1):
            if decision(profile, (i, j)) == "admitted-paper-only":
                result.append((i, j))
    return result


def main():
    p = Profile((1, 2), (2, 4), (4, 6), 12)
    result = feasible(p)
    expected = [(1, 2), (1, 3), (1, 4), (1, 5), (1, 6),
                (2, 2), (2, 3), (2, 4), (2, 5), (2, 6),
                (3, 2), (3, 3), (3, 4), (4, 2), (4, 3)]
    need(result == expected, "enumeration witness")
    need(decision(p, (4, 6)) == "outside-coupled-budget", "corner")
    need(decision(p, (5, 2)) == "outside-axis-range", "axis first")
    need(decision(p, (2, 0)) == "invalid-shape", "unavailable")
    need(decision(p, (2, 6)) == "admitted-paper-only", "exact budget")
    need(decision(p, (2, 4)) == "admitted-paper-only", "preferred")
    frontier = [s for s in result if not any(p != s and p[0] >= s[0] and p[1] >= s[1] for p in result)]
    need(frontier == [(2, 6), (3, 4), (4, 3)], "three incomparable upper shapes")
    for profile, reason in [
        (Profile((1, 2), (2, 7), (4, 6), 12), "unordered profile"),
        (Profile((1, 2), (4, 5), (4, 6), 12), "preferred infeasible"),
    ]:
        try:
            well_formed(profile)
        except ValueError as err:
            need(str(err) == reason, "wrong rejection")
        else:
            raise RuntimeError("bad profile accepted")
    print("15 feasible pairs in 4x5 coordinate rectangle; upper frontier (2,6),(3,4),(4,3)")
    print("axis-wise corner (4,6) violates coupled budget; exact budget admitted")
    print("invalid shapes, out-of-range axes and malformed profile controls verified")
    print("arithmetic metadata only; no tensor allocation, model or backend")


if __name__ == "__main__":
    main()
