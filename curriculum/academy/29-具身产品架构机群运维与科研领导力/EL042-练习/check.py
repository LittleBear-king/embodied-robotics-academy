CAP = (24, 12)
PACKAGES = {
    "same-reader": {"plain": (16, 8), "annotated": (18, 10)},
    "independent": {"plain": (20, 11), "annotated": (25, 12)},
    "independent-slim": {"plain": (19, 11), "annotated": (23, 12)},
    "incomplete": {"plain": (10, 5), "annotated": (None, 6)},
}

def classify(vector):
    if any(v is not None and v < 0 for v in vector):
        raise ValueError("negative resource")
    if any(v is not None and v > lim for v, lim in zip(vector, CAP)):
        return "out"
    if any(v is None for v in vector):
        return "unknown"
    return "within"

def robust(package):
    values = [classify(v) for v in package.values()]
    if not values:
        return "not-evaluable"
    if "out" in values:
        return "not-robust"
    return "unknown" if "unknown" in values else "robust"

def check(label, got, want):
    if got != want:
        raise ValueError(f"{label}: {got!r} != {want!r}")
    print(f"{label}: {got}")

check("same-reader-resource-only", robust(PACKAGES["same-reader"]), "robust")
check("independent-plain", classify(PACKAGES["independent"]["plain"]), "within")
check("independent-annotated", classify(PACKAGES["independent"]["annotated"]), "out")
check("independent-robustness", robust(PACKAGES["independent"]), "not-robust")
check("slim", robust(PACKAGES["independent-slim"]), "robust")
check("missing", robust(PACKAGES["incomplete"]), "unknown")
check("empty", robust({}), "not-evaluable")
check("both-boundaries", classify(CAP), "within")
check("violated-despite-missing", classify((None, 13)), "out")
try:
    classify((-1, 6))
except ValueError:
    print("negative rejected")
else:
    raise RuntimeError("negative accepted")
