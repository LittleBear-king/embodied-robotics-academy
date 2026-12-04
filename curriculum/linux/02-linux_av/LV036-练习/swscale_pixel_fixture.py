"""LV036: small owned planes and only supported swscale operations; no media I/O."""
import argparse
from contextlib import contextmanager
import ctypes as C
import hashlib
import json

W = H = 4
ALIGN = STRIDE = 64
POINT = 0x10
ITU601 = 5
PACKED = ("RGB24", "BGR24")
NEGATIVES = {
    "short-stride": "ROW_STRIDE",
    "missing-chroma": "PLANE_LAYOUT",
    "nonsequential-slice": "SLICE_ORDER",
    "uneven-chroma-height": "CHROMA_SLICE",
    "stale-scope": "WRONG_SCOPE",
    "full-as-limited": "RANGE_MISMATCH",
    "wrong-matrix": "MATRIX_MISMATCH",
    "rgb-label": "PACKING_MISMATCH",
    "padding-as-data": "PAYLOAD_WIDTH",
    "prefix-as-complete": "CONVERSION_INCOMPLETE",
    "abandon-as-drain": "PUBLICATION_INCOMPLETE",
    "duplicate-delivery": "ROW_IDENTITY",
}


class Reject(Exception):
    pass


def require(ok, why):
    if not ok:
        raise Reject(why)


def native(ok, why):
    if not ok:
        raise RuntimeError(why)


def f(lib, symbol, ret, *args):
    fn = getattr(lib, symbol)
    fn.restype, fn.argtypes = ret, args
    return fn


class API:
    def __init__(self):
        sw, av = [C.CDLL(name) for name in ("libswscale.so.7", "libavutil.so.58")]
        self.versions = [f(lib, ver, C.c_uint)()
                         for lib, ver in ((sw, "swscale_version"), (av, "avutil_version"))]
        native([v >> 16 for v in self.versions] == [7, 58], "UNSUPPORTED_ABI")
        i, p = C.c_int, C.c_void_p
        ip, pp, ipp = C.POINTER(i), C.POINTER(p), C.POINTER(C.POINTER(i))
        self.pixel = f(av, "av_get_pix_fmt", i, C.c_char_p)
        self.create = f(sw, "sws_getContext", p, i, i, i, i, i, i, i, p, p, p)
        self.destroy = f(sw, "sws_freeContext", None, p)
        self.scale = f(sw, "sws_scale", i, p, pp, ip, i, i, pp, ip)
        self.coeff = f(sw, "sws_getCoefficients", ip, i)
        self.set_colors = f(sw, "sws_setColorspaceDetails", i, p, ip, i, ip, i, i, i, i)
        self.get_colors = f(sw, "sws_getColorspaceDetails", i, p, ipp, ip, ipp, ip, ip, ip, ip)
        f(av, "av_log_set_level", None, i)(-8)

    @contextmanager
    def context(self, src, dst):
        a, b = self.pixel(src.lower().encode()), self.pixel(dst.lower().encode())
        native(a >= 0 and b >= 0, "PIXEL_FORMAT")
        ctx = self.create(W, H, a, W, H, b, POINT, None, None, None)
        native(ctx, "SWS_CONTEXT")
        try:
            yield ctx
        finally:
            self.destroy(ctx)

    def color(self, ctx, full):
        coeff = self.coeff(ITU601)
        native(coeff and self.set_colors(ctx, coeff, int(full), coeff, 1, 0,
                                        1 << 16, 1 << 16) >= 0, "SET_RANGE")
        inv, tab = C.POINTER(C.c_int)(), C.POINTER(C.c_int)()
        source, dest, brightness, contrast, saturation = [C.c_int() for _ in range(5)]
        rc = self.get_colors(ctx, C.byref(inv), C.byref(source), C.byref(tab), C.byref(dest),
                             C.byref(brightness), C.byref(contrast), C.byref(saturation))
        native(rc >= 0 and bool(inv) and bool(tab) and source.value == int(full)
               and dest.value == 1 and tuple(inv[j] for j in range(4)) ==
               tuple(coeff[j] for j in range(4)), "COLOR_READBACK")
        return {"matrix": "BT601", "range": "full" if source.value else "limited"}


class Plane:
    def __init__(self, rows, width, fill):
        self.rows, self.width = rows, width
        self.buf = (C.c_uint8 * (ALIGN - 1 + STRIDE * (rows + 2)))()
        self.start = (C.addressof(self.buf) + ALIGN - 1) & ~(ALIGN - 1)
        C.memset(self.start, fill, STRIDE * (rows + 2))

    def fill(self, rows):
        native(len(rows) == self.rows and all(len(row) == self.width for row in rows),
               "FIXTURE_PLANE")
        for y, row in enumerate(rows):
            C.memmove(self.start + y * STRIDE, bytes(row), self.width)

    def row(self, y):
        native(0 <= y < self.rows, "OWNED_ROW_ONLY")
        return tuple(C.string_at(self.start + y * STRIDE, self.width))


def expected_layout(fmt):
    if fmt in PACKED:
        return [(H, 3 * W)]
    if fmt == "YUV420P":
        return [(H, W), (H // 2, W // 2), (H // 2, W // 2)]
    raise Reject("PLANE_LAYOUT")


def validate_plane_contract(fmt, descriptors):
    expected = expected_layout(fmt)
    require([(rows, width) for rows, width, stride in descriptors] == expected,
            "PLANE_LAYOUT")
    require(all(stride >= width for rows, width, stride in descriptors), "ROW_STRIDE")


def check_slice(fmt, y, height, expected_y):
    require(y == expected_y and 0 <= y < H and 0 < height <= H-y, "SLICE_ORDER")
    if fmt == "YUV420P":
        require(y % 2 == 0 and height % 2 == 0, "CHROMA_SLICE")


def scale_slice(api, ctx, fmt, ip, dst, y, height, expected_y):
    validate_plane_contract(fmt, [(p.rows, p.width, STRIDE) for p in ip])
    check_slice(fmt, y, height, expected_y)
    shift = [(y//2 if fmt == "YUV420P" and j else y) * STRIDE
             for j in range(len(ip))]
    src = (C.c_void_p * 4)(*[p.start + delta for p, delta in zip(ip, shift)])
    src_stride = (C.c_int * 4)(*([STRIDE] * len(ip)))
    # The destination address is the origin of the entire output, not of the input slice.
    out = (C.c_void_p * 4)(dst.start)
    out_stride = (C.c_int * 4)(STRIDE)
    count = api.scale(ctx, src, src_stride, y, height, out, out_stride)
    native(count == height, f"FIXTURE_EXPECTED_ROWS {count} vs {height}")
    return count


def triple_rows(dst, count):
    out = []
    for y in range(count):
        row = dst.row(y)
        out.append([row[i:i+3] for i in range(0, len(row), 3)])
    return out


def contract(report, *, plan, packing, pixel_bytes, matrix=None, color_range=None):
    require(report["scope"] == plan, "WRONG_SCOPE")
    if matrix:
        require(report["matrix"] == matrix, "MATRIX_MISMATCH")
    if color_range:
        require(report["range"] == color_range, "RANGE_MISMATCH")
    require(report["packing"] == packing, "PACKING_MISMATCH")
    require(report["valid_row_bytes"] == pixel_bytes, "PAYLOAD_WIDTH")


def full_drain(report):
    converted = sum(report["returned"])
    require(converted == H, "CONVERSION_INCOMPLETE")
    delivered, discarded = report["delivered"], report["discarded"]
    require(sorted(delivered + discarded) == list(range(H)), "ROW_IDENTITY")
    require(not discarded and delivered == list(range(H)), "PUBLICATION_INCOMPLETE")


def packed(api, mode):
    a, b = Plane(H, 3*W, 173), Plane(H, 3*W, 239)
    a.fill([tuple(x for j in range(W) for x in (229-11*j-y, 7+4*j+y, 19+j+7*y))
            for y in range(H)])
    desired = {"full": ((0, 4),), "sliced": ((0, 2), (2, 2)),
               "prefix": ((0, 2),), "lost_tail": ((0, 2), (2, 2))}[mode]
    steps, slices = [], []
    pos = 0
    with api.context("RGB24", "BGR24") as sw:
        for start, height in desired:
            got = scale_slice(api, sw, "RGB24", [a], b, start, height, pos)
            steps.append(got)
            slices.append({"start": start, "input_rows": height, "output_rows": got})
            pos += height
    delivered = list(range(2 if mode == "lost_tail" else pos))
    discarded = [2, 3] if mode == "lost_tail" else []
    report = {"scope": "packed-C1", "packing": "BGR24", "stride": STRIDE,
              "valid_row_bytes": 3*W, "returned": steps, "slices": slices,
              "pixels": triple_rows(b, pos),
              "delivered": delivered, "discarded": discarded,
              "unconverted": list(range(pos, H)), "normal_drain": mode in ("full", "sliced")}
    contract(report, plan="packed-C1", packing="BGR24", pixel_bytes=12)
    if report["normal_drain"]:
        full_drain(report)
    return report


def colors(api, key):
    a, b, c = [Plane(h, w, 173) for h, w in expected_layout("YUV420P")]
    dst = Plane(H, 3*W, 239)
    luma, u, v = (16, 64, 126, 235), 128, 128
    if key in ("uv", "vu"):
        luma = (100,)*W
        u, v = (94, 178) if key == "uv" else (178, 94)
    a.fill([luma]*H)
    b.fill([(u,)*b.width]*b.rows)
    c.fill([(v,)*c.width]*c.rows)
    digest = hashlib.sha256(bytes(x for p in (a, b, c) for y in range(p.rows) for x in p.row(y)))
    with api.context("YUV420P", "RGB24") as sw:
        params = api.color(sw, full=(key == "full"))
        count = scale_slice(api, sw, "YUV420P", [a, b, c], dst, 0, H, 0)
    report = {"scope": "color-C1", "packing": "RGB24", "valid_row_bytes": 3*W,
              "input_sha256": digest.hexdigest(), "returned": count,
              "pixels": triple_rows(dst, count), **params}
    contract(report, plan="color-C1", packing="RGB24", pixel_bytes=12, matrix="BT601",
             color_range="full" if key == "full" else "limited")
    return report


def negative(api, name):
    if name == "short-stride":
        return validate_plane_contract("RGB24", [(4,12,11)])
    if name == "missing-chroma":
        return validate_plane_contract("YUV420P", [(4,4,64), (2,2,64)])
    if name == "nonsequential-slice":
        return check_slice("RGB24", 2, 2, 0)
    if name == "uneven-chroma-height":
        return check_slice("YUV420P", 0, 1, 0)
    if name in ("full-as-limited", "wrong-matrix"):
        r = colors(api, "full")
        return contract(r, plan="color-C1", packing="RGB24", pixel_bytes=12,
                        matrix="BT709" if name == "wrong-matrix" else "BT601",
                        color_range="limited" if name == "full-as-limited" else "full")
    r = packed(api, "prefix" if name == "prefix-as-complete" else
               "lost_tail" if name == "abandon-as-drain" else "full")
    if name in ("stale-scope", "rgb-label", "padding-as-data"):
        return contract(r, plan="packed-C0" if name == "stale-scope" else "packed-C1",
                        packing="RGB24" if name == "rgb-label" else "BGR24",
                        pixel_bytes=64 if name == "padding-as-data" else 12)
    if name == "duplicate-delivery":
        r["delivered"] = [0,1,2,2]
    full_drain(r)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    options = p.add_mutually_exclusive_group(required=True)
    options.add_argument("--evidence", action="store_true")
    options.add_argument("--reject", choices=NEGATIVES)
    args = p.parse_args()
    try:
        api = API()
    except (OSError, AttributeError, RuntimeError) as exc:
        p.exit(69, f"NATIVE UNAVAILABLE (not verified): {exc}\n")
    try:
        if args.evidence:
            d = {"packed": {k: packed(api,k) for k in ("full","sliced","prefix","lost_tail")},
                 "color": {k: colors(api,k) for k in ("limited","full","uv","vu")},
                 "versions": api.versions}
            print(json.dumps(d, sort_keys=True, separators=(",", ":")))
            return 0
        try:
            negative(api, args.reject)
        except Reject as exc:
            if str(exc) == NEGATIVES[args.reject]:
                print(f"REJECT {args.reject} {exc}")
                return 241 + tuple(NEGATIVES).index(args.reject)
            raise
        p.exit(1, f"UNEXPECTED ACCEPT {args.reject}\n")
    except (Reject, OSError, RuntimeError) as exc:
        p.exit(70, f"EXPERIMENT ERROR {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
