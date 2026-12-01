"""Exact synthetic tangential planetary load allocation; no real design verdict."""
from fractions import Fraction as Q


def allocate(total, branches):
    """total [N]; branches (identifier, N/mm, mm) with front-side onset."""
    total = Q(total)
    ordered = sorted((Q(g), str(name), Q(k)) for name, k, g in branches)
    if total < 0 or not ordered or any(k <= 0 or g < 0 for g, _, k in ordered):
        raise ValueError("require nonnegative load and gaps, positive stiffness")
    if len({name for _, name, _ in ordered}) != len(ordered):
        raise ValueError("duplicate identifiers")
    if not total:
        return ordered[0][0], {name: Q(0) for _, name, _ in ordered}, None
    sum_k = sum_kg = Q(0)
    for i, (g, name, k) in enumerate(ordered):
        sum_k += k
        sum_kg += k * g
        x = (total + sum_kg) / sum_k
        if i == len(ordered) - 1 or x <= ordered[i + 1][0]:
            break
    forces = {name: k * max(Q(0), x - g) for g, name, k in ordered}
    assert sum(forces.values()) == total
    return x, forces, max(forces.values()) * len(forces) / total


TRIO = (("A", 600, 0), ("B", 600, "0.020"), ("C", 300, "0.040"))


def torques(total):
    """Signs of external torques on the gearset for fixed ring, Nm."""
    total = Q(total)
    return total * Q("0.010"), total * Q("0.030"), -total * Q("0.040")


def main():
    for total in (0, 6, 12, 18, 36, 60, 120):
        x, f, km = allocate(total, TRIO)
        print(f"{total:3} N x={float(x):.6f} mm",
              " ".join(f"{name}={float(value):.3f} N" for name, value in f.items()),
              f"K={float(km):.4f}" if km is not None else "K undefined",
              "external torques Nm", tuple(float(v) for v in torques(total)))


if __name__ == "__main__":
    main()
