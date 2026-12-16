"""Finite orthogonal strip shadows of a fictional 2-by-3 paper board."""
from itertools import product

H, W = 2, 3
TAGS = ("on", "off", "hidden")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(rows, cols):
    need(len(rows) == H and len(cols) == W, "wrong silhouette size")
    need(all(t in TAGS for t in (*rows, *cols)), "unknown silhouette symbol")


def agrees(tag, bit):
    return tag == "hidden" or (tag == "on") == bit


def by_full_grid(rows, cols):
    validate(rows, cols)
    worlds = []
    for flat in product((0, 1), repeat=H * W):
        if all(agrees(rows[i], any(flat[i * W:(i + 1) * W])) for i in range(H)) and all(
                agrees(cols[j], any(flat[j::W])) for j in range(W)):
            worlds.append(flat)
    return tuple(worlds)


def by_row_subsets(rows, cols):
    validate(rows, cols)
    # Encode a different construction using only the columns not forbidden.
    available = tuple(j for j, tag in enumerate(cols) if tag != "off")
    must = {j for j, tag in enumerate(cols) if tag == "on"}
    row_options = []
    for tag in rows:
        allowed = []
        for mask in range(1 << len(available)):
            take = {j for shift, j in enumerate(available) if mask & (1 << shift)}
            if (tag != "on" or take) and (tag != "off" or not take):
                allowed.append(take)
        row_options.append(allowed)
    worlds = []
    for selection in product(*row_options):
        union = set().union(*selection)
        if must <= union:
            worlds.append(tuple(int(j in take) for take in selection for j in range(W)))
    return tuple(sorted(worlds))


def stats(worlds):
    if not worlds:
        return ("incompatible",)
    index = range(H * W)
    forced_in = tuple(i for i in index if all(w[i] for w in worlds))
    forced_out = tuple(i for i in index if not any(w[i] for w in worlds))
    ambiguous = tuple(i for i in index if i not in forced_in and i not in forced_out)
    return (len(worlds), min(map(sum, worlds)), max(map(sum, worlds)),
            forced_in, forced_out, ambiguous)


def reject(row, col, expected):
    for f in (by_full_grid, by_row_subsets):
        try:
            f(row, col)
        except ValueError as exc:
            need(str(exc) == expected, "wrong rejection")
        else:
            raise RuntimeError("invalid view accepted")


def main():
    main_r = ("on", "on")
    main_c = ("on", "on", "off")
    for f in (by_full_grid, by_row_subsets):
        w = f(main_r, main_c)
        need((1, 0, 0, 0, 1, 0) in w and (0, 1, 0, 1, 0, 0) in w, "lost ambiguity")
        need(stats(w) == (7, 2, 4, (), (2, 5), (0, 1, 3, 4)), "full-view counts")
        need(stats(f(("on", "off"), ("off", "on", "off"))) ==
             (1, 1, 1, (1,), (0, 2, 3, 4, 5), ()), "unique witness")
        need(stats(f(("off", "off"), ("on", "hidden", "off"))) ==
             ("incompatible",), "missed view contradiction")
        need(len(f(main_r, ("on", "on", "hidden"))) > len(w), "hidden treated off")
        need(len(f(("hidden",) * H, ("hidden",) * W)) == 64, "no-evidence universes")
    reject(("on",), main_c, "wrong silhouette size")
    reject(main_r, ("off",) * 4, "wrong silhouette size")
    reject(("on", "gray"), main_c, "unknown silhouette symbol")
    reject(main_r, ("on", "off", False), "unknown silhouette symbol")
    count = 0
    for labels in product(TAGS, repeat=H + W):
        rows, cols = labels[:H], labels[H:]
        need(by_full_grid(rows, cols) == by_row_subsets(rows, cols), "models differ")
        count += 1
    print("finite_view_pairs", count)
    print("format_controls", 4)
    print("worked_or_scope_controls", 6)
    print("ambiguous_fixture_summary", stats(by_full_grid(main_r, main_c)))


if __name__ == "__main__":
    main()
