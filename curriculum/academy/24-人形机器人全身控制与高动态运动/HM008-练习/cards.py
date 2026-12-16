"""Paper rectangles and a printed line only; no real model or collision engine."""
CORNERS = ((-2, -1), (2, -1), (2, 0), (-2, 0))
TABLE = (((1,0),(0,1)), ((0,-1),(1,0)), ((-1,0),(0,-1)), ((0,1),(-1,0)))
CASES = {
    "both_flat": (((0,1),0,0),((6,1),0,0)),
    "zero_label_bias": (((0,1),0,1),((6,1),0,0)),
    "above_line": (((0,1),0,0),((6,2),0,0)),
    "turned_above": (((0,3),1,0),((6,1),0,0)),
    "frame_shift": (((5,8),0,0),((11,8),0,0)),
}


def need(ok, note):
    if not ok:
        raise RuntimeError(note)


def repeated(point, count):
    x,z = point
    for _ in range(count % 4):
        x,z = -z,x
    return x,z


def by_table(point, count):
    return tuple(sum(a*b for a,b in zip(row,point,strict=True)) for row in TABLE[count%4])


def finish(card, floor, rotation):
    anchor, code, bias = card
    heights = tuple(anchor[1]+rotation(p,code+bias)[1]-floor for p in CORNERS)
    return heights, min(heights), tuple(i for i,h in enumerate(heights) if h==0)


def main():
    expected = {
        "both_flat": ((0,(0,1)),(0,(0,1))),
        "zero_label_bias": ((-1,()),(0,(0,1))),
        "above_line": ((0,(0,1)),(1,())),
        "turned_above": ((1,()),(0,(0,1))),
        "frame_shift": ((0,(0,1)),(0,(0,1))),
    }
    for label,pair in CASES.items():
        floor = 7 if label=="frame_shift" else 0
        direct = tuple(finish(c,floor,by_table) for c in pair)
        alternate = tuple(finish(c,floor,repeated) for c in pair)
        need(direct == alternate and tuple((m,hits) for _,m,hits in direct)==expected[label], label)
        print(label, direct)
    need(finish(CASES["frame_shift"][0],0,repeated)[1] == 7, "floor_not_shifted")
    print("checks=turn_table_vs_repeat,label_offset,each_card,shared_reference_shift")


if __name__ == "__main__":
    main()
