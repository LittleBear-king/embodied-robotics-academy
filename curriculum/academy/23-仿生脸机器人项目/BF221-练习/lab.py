"""Orthographic synthetic pixel tracking. No cameras, assets, models or hardware."""
import argparse
import csv
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from pathlib import Path
import struct
import zlib

WIDTH, HEIGHT = 96, 80
BG, MASK = (15, 27, 44), (80, 88, 102)
COLORS = {"anchor": (248, 235, 180), "lip": (248, 90, 104), "cheek": (57, 215, 186)}
REF = {"anchor": (0, 0, 0), "lip": (4, 0, 3), "cheek": (-4, 5, -4)}


@dataclass(frozen=True)
class Image:
    source_frame: int
    pixels: bytes


# root translation, local lip offset, front mask, side mask, side frame shift, side y perturbation
CASES = (
    ((0,0,0), (0,0,0), (), (), 0, 0),
    ((2,1,-2), (1,-1,2), (), (), 0, 0),
    ((3,2,-1), (2,-2,3), ("lip",), (), 0, 0),
    ((4,1,0), (3,0,4), (), ("lip",), 0, 0),
    ((1,-1,-2), (2,-1,1), ("lip",), ("lip",), 0, 0),
    ((-1,1,1), (1,2,-1), (), ("anchor",), 0, 0),
    ((3,1,2), (2,1,2), (), (), 1, 0),
    ((0,1,0), (0,0,1), (), (), 0, 1),
)


def render(index, view):
    root, lip, front_mask, side_mask, shift, bias = CASES[index]
    image = bytearray(bytes(BG) * (WIDTH*HEIGHT))
    centers = {}

    def square(u, v, radius, color):
        assert radius <= u < WIDTH-radius and radius <= v < HEIGHT-radius
        for y in range(v-radius, v+radius+1):
            s = 3 * (y*WIDTH+u-radius)
            image[s:s+(2*radius+1)*3] = bytes(color) * (2*radius+1)

    for part, initial in REF.items():
        d = lip if part == "lip" else (0,0,0)
        x, y, z = (a+b+c for a,b,c in zip(initial,root,d))
        if view == "side" and part == "lip":
            y += bias
        u, v = 48 + 2*(x if view == "front" else z), 40 - 2*y
        centers[part] = u, v
        square(u, v, 1, COLORS[part])
    for part in front_mask if view == "front" else side_mask:
        square(*centers[part], 2, MASK)
    return Image(index if view == "front" else index+shift, bytes(image))


def track(img, part):
    color = bytes(COLORS[part])
    hits = [(i % WIDTH, i // WIDTH) for i in range(WIDTH*HEIGHT)
            if img.pixels[3*i:3*i+3] == color]
    if len(hits) != 9:
        return None
    u = sum(p[0] for p in hits)
    v = sum(p[1] for p in hits)
    if u % 9 or v % 9:
        return None
    u, v = u//9, v//9
    if set(hits) != {(u+dx, v+dy) for dx in (-1,0,1) for dy in (-1,0,1)}:
        return None
    return u, v


def local_shift(ref, img, part, expected, scale=2):
    if scale <= 0:
        raise ValueError("invalid calibration")
    if img.source_frame != expected or ref.source_frame != 0:
        return (None, None), "time_mismatch"
    r, p = track(ref, part), track(img, part)
    rr, pp = track(ref, "anchor"), track(img, "anchor")
    if r is None or p is None:
        return (None, None), "marker_missing"
    if rr is None or pp is None:
        return (None, None), "anchor_missing"
    du = (p[0]-pp[0]) - (r[0]-rr[0])
    dv = (p[1]-pp[1]) - (r[1]-rr[1])
    return (Q(du, scale), Q(-dv, scale)), "valid"


def reconstruct(refs, views, part, frame):
    (x, yf), fs = local_shift(refs[0], views[0], part, frame)
    (z, ys), ss = local_shift(refs[1], views[1], part, frame)
    if yf is not None and ys is not None and yf != ys:
        return (x, None, z), fs, ss, "vertical_conflict"
    y = yf if yf is not None else ys
    joined = "joint" if x is not None and y is not None and z is not None else "partial"
    return (x, y, z), fs, ss, joined


def audit():
    views = tuple((render(i,"front"),render(i,"side")) for i in range(len(CASES)))
    rows = tuple(reconstruct(views[0], pair, "lip", i) for i, pair in enumerate(views))
    assert rows == (
        ((0,0,0), "valid", "valid", "joint"),
        ((1,-1,2), "valid", "valid", "joint"),
        ((None,-2,3), "marker_missing", "valid", "partial"),
        ((3,0,None), "valid", "marker_missing", "partial"),
        ((None,None,None), "marker_missing", "marker_missing", "partial"),
        ((1,2,None), "valid", "anchor_missing", "partial"),
        ((2,1,None), "valid", "time_mismatch", "partial"),
        ((0,None,1), "valid", "valid", "vertical_conflict"),
    )
    assert reconstruct(views[0], views[1], "cheek", 1)[0] == (0,0,0)
    assert track(views[1][0], "cheek") != track(views[0][0], "cheek")
    assert track(views[5][1], "lip") is not None and track(views[5][1], "anchor") is None
    assert local_shift(replace(views[2][0], source_frame=0), views[1][0], "lip", 1)[1] == "marker_missing"
    bad = bytearray(views[0][0].pixels)
    bad[0:3] = bytes(COLORS["lip"])
    assert track(replace(views[0][0], pixels=bytes(bad)), "lip") is None
    try:
        local_shift(views[0][0], views[1][0], "lip", 1, scale=0)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid calibration accepted")
    return views, rows


def png(data):
    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))
    stride = WIDTH*3
    pixels = b"".join(b"\0"+data[i:i+stride] for i in range(0,len(data),stride))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH,HEIGHT,8,2,0,0,0))
            + chunk(b"IDAT",zlib.compress(pixels)) + chunk(b"IEND",b""))


def save(root, views, rows):
    root.mkdir()
    html = ['<!doctype html><meta charset="utf-8"><title>合成正侧标记</title>'
            '<h1>红=唇、青=面颊、浅黄=头参考、灰=遮挡</h1>'
            '<table><tr><th>帧</th><th>正视</th><th>侧视</th></tr>']
    for i, (front,side) in enumerate(views):
        for name,img in (("front",front),("side",side)):
            (root/f"{i}-{name}.png").write_bytes(png(img.pixels))
        html.append(f'<tr><td>{i} / 侧帧{side.source_frame}</td>'
                    f'<td><img width="192" src="{i}-front.png" alt="正视"></td>'
                    f'<td><img width="192" src="{i}-side.png" alt="侧视"></td></tr>')
    (root/"index.html").write_text("".join(html)+"</table>", encoding="utf-8")
    with (root/"tracks.csv").open("x",encoding="utf-8",newline="") as f:
        w = csv.writer(f)
        w.writerow(("frame","marker","front_pixels","side_pixels","x","y","z","front_status","side_status","fusion"))
        for i,pair in enumerate(views):
            for part in ("lip","cheek"):
                xyz,fs,ss,j = reconstruct(views[0], pair, part, i)
                w.writerow((i,part,track(pair[0],part),track(pair[1],part),*xyz,fs,ss,j))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--new-dir",type=Path)
    args = ap.parse_args()
    views, rows = audit()
    print("SYNTHETIC ORTHOGRAPHIC PIXELS ONLY")
    for i, (xyz,f,s,j) in enumerate(rows):
        print(i, tuple(str(x) if x is not None else "unknown" for x in xyz), f,s,j)
    if args.new_dir:
        save(args.new_dir,views,rows)
    print("checks passed")
