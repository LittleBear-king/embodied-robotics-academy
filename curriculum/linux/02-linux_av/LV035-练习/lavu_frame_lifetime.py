"""LV035. Decode two owned PGM images; use AVFrame/AVBufferRef APIs only."""
import argparse
from contextlib import ExitStack
import ctypes as C
import errno
import hashlib
import json

AGAIN = -errno.EAGAIN
EOF = -int.from_bytes(b"EOF ", "little")
PADDING = 64  # AV_INPUT_BUFFER_PADDING_SIZE, FFmpeg 6.1; payload excludes it.
NEGATIVES = {
    "clone-empty": "EMPTY_FRAME",
    "occupied-destination": "OCCUPIED_DESTINATION",
    "stale-ticket": "STALE_FRAME",
    "freed-shell": "FRAME_FREED",
    "released-borrow": "BORROW_EXPIRED",
    "write-shared": "SHARED_NOT_WRITABLE",
    "codec-eof-as-app-empty": "FRAME_TAIL_PENDING",
    "abort-as-drain": "DISCARDED_FRAME",
    "prefix-as-drain": "NO_DECODER_EOF",
    "double-dispose": "ALREADY_DISPOSED",
    "stale-after-detach": "BORROW_EXPIRED",
    "borrow-cross-owner": "BORROW_EXPIRED",
}


class Invalid(Exception):
    pass


def require(ok, why):
    if not ok:
        raise Invalid(why)


def native(ok, why):
    if not ok:
        raise RuntimeError(why)


def fn(lib, name, result, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = result, args
    return f


class API:
    def __init__(self):
        codec, util = [C.CDLL(s) for s in ("libavcodec.so.60", "libavutil.so.58")]
        p, pp, i, s = C.c_void_p, C.POINTER(C.c_void_p), C.c_int, C.c_char_p
        self.versions = [fn(lib, name, C.c_uint)() for lib, name in
                         ((codec, "avcodec_version"), (util, "avutil_version"))]
        native([v >> 16 for v in self.versions] == [60, 58], "UNSUPPORTED_ABI")
        self.decoder = fn(codec, "avcodec_find_decoder_by_name", p, s)
        self.alloc_ctx = fn(codec, "avcodec_alloc_context3", p, p)
        self.open_ctx = fn(codec, "avcodec_open2", i, p, p, pp)
        self.free_ctx = fn(codec, "avcodec_free_context", None, pp)
        self.send = fn(codec, "avcodec_send_packet", i, p, p)
        self.recv = fn(codec, "avcodec_receive_frame", i, p, p)
        self.alloc_pkt = fn(codec, "av_packet_alloc", p)
        self.from_data = fn(codec, "av_packet_from_data", i, p, p, i)
        self.free_pkt = fn(codec, "av_packet_free", None, pp)
        self.mallocz = fn(util, "av_mallocz", p, C.c_size_t)
        self.free_raw = fn(util, "av_free", None, p)
        self.alloc_frame = fn(util, "av_frame_alloc", p)
        self.free_frame = fn(util, "av_frame_free", None, pp)
        self.unref = fn(util, "av_frame_unref", None, p)
        self.ref = fn(util, "av_frame_ref", i, p, p)
        self.clone = fn(util, "av_frame_clone", p, p)
        self.move = fn(util, "av_frame_move_ref", None, p, p)
        self.plane = fn(util, "av_frame_get_plane_buffer", p, p, i)
        self.refs = fn(util, "av_buffer_get_ref_count", i, p)
        self.is_writable = fn(util, "av_frame_is_writable", i, p)
        self.make_writable = fn(util, "av_frame_make_writable", i, p)
        self.set_option = fn(util, "av_opt_set_int", i, p, s, C.c_int64, i)
        fn(util, "av_log_set_level", None, i)(-8)


def pgm(ticket):
    return b"P5\n8 8\n255\n" + bytes(24 * ticket + (3 * x + 5 * y) % 32
                                     for y in range(8) for x in range(8))


class Frame:
    def __init__(self, api, ptr=None, ticket=None):
        self.api = api
        self.ptr = C.c_void_p(api.alloc_frame() if ptr is None else ptr)
        native(self.ptr.value, "FRAME_ALLOC")
        self.ticket = ticket
        self.epoch = 0

    def alive(self):
        require(self.ptr.value, "FRAME_FREED")

    def own(self):
        self.alive()
        require(self.ticket is not None, "EMPTY_FRAME")

    def empty(self):
        self.alive()
        require(self.ticket is None, "OCCUPIED_DESTINATION")

    def check(self, ticket):
        self.own()
        require(self.ticket == ticket, "STALE_FRAME")

    def assign(self, ticket):
        self.ticket = ticket
        self.epoch += 1

    def probe(self):
        self.own()
        # This returned AVBufferRef is borrowed. Never store it or unref it.
        plane = self.api.plane(self.ptr, 0)
        native(plane, "PLANE0_BUFFER")
        n = self.api.refs(plane)
        w = self.api.is_writable(self.ptr)
        native(n >= 1 and w in (0, 1), "BUFFER_REPORT")
        return {"ticket": self.ticket, "refs": n, "writable": bool(w)}

    def clone(self):
        self.own()
        ptr = self.api.clone(self.ptr)
        native(ptr, "FRAME_CLONE")
        return Frame(self.api, ptr, self.ticket)

    def transfer(self, dst, mode):
        self.own()
        dst.empty()
        old = self.ticket
        if mode == "ref":
            native(self.api.ref(dst.ptr, self.ptr) == 0, "FRAME_REF")
        else:
            native(mode == "move", "TRANSFER_MODE")
            self.api.move(dst.ptr, self.ptr)
            self.assign(None)
        dst.assign(old)

    def writable_copy(self):
        self.own()
        native(self.api.make_writable(self.ptr) == 0, "FRAME_MAKE_WRITABLE")
        self.epoch += 1

    def require_writable(self):
        require(self.probe()["writable"], "SHARED_NOT_WRITABLE")

    def borrow(self):
        self.own()
        return (self, self.epoch, self.ticket)

    def borrow_probe(self, token):
        require(self.ptr.value and (self, self.epoch, self.ticket) == token and
                self.ticket is not None, "BORROW_EXPIRED")
        return self.probe()

    def drop(self):
        self.own()
        self.api.unref(self.ptr)
        self.assign(None)

    def free(self):
        self.alive()
        self.api.free_frame(C.byref(self.ptr))
        native(not self.ptr.value, "FRAME_FREE_NULL")
        self.assign(None)

    def cleanup(self):
        if self.ptr.value:
            self.free()


class Decoder:
    def __init__(self, api):
        self.api = api
        kind = api.decoder(b"pgm")
        native(kind, "PGM_DECODER")
        self.ptr = C.c_void_p(api.alloc_ctx(kind))
        native(self.ptr.value, "DECODER_ALLOC")
        try:
            native(api.set_option(self.ptr, b"threads", 1, 0) == 0, "THREAD_OPTION")
            native(api.open_ctx(self.ptr, kind, None) == 0, "OPEN_CODEC")
        except BaseException:
            self.close()
            raise

    def picture(self, slot, ticket):
        slot.empty()
        p = C.c_void_p(self.api.alloc_pkt())
        native(p.value, "ALLOC_PACKET")
        try:
            data = pgm(ticket)
            ptr = self.api.mallocz(len(data) + PADDING)
            native(ptr, "ALLOC_PADDED_INPUT")
            C.memmove(ptr, data, len(data))
            rc = self.api.from_data(p, ptr, len(data))
            if rc < 0:
                self.api.free_raw(ptr)
                raise RuntimeError(f"PACKET_FROM_DATA {rc}")
            native(self.api.send(self.ptr, p) == 0, "SEND_PGM")
        finally:
            self.api.free_pkt(C.byref(p))
        native(self.api.recv(self.ptr, slot.ptr) == 0, "GET_PICTURE")
        slot.assign(ticket)
        pending = Frame(self.api)
        try:
            native(self.api.recv(self.ptr, pending.ptr) == AGAIN, "FIXTURE_EXPECTS_AGAIN")
        finally:
            pending.cleanup()

    def drain(self, spare):
        spare.empty()
        native(self.api.send(self.ptr, None) == 0, "SEND_NULL")
        native(self.api.recv(self.ptr, spare.ptr) == EOF, "EXPECTED_PGM_EOF")

    def close(self):
        if self.ptr.value:
            self.api.free_ctx(C.byref(self.ptr))
            native(not self.ptr.value, "CONTEXT_FREE_NULL")


def verify_drain(eof, live, discarded):
    require(eof, "NO_DECODER_EOF")
    require(not live, "FRAME_TAIL_PENDING")
    require(not discarded, "DISCARDED_FRAME")


def dispose(live, done, dropped, label, use):
    require(label in live, "ALREADY_DISPOSED")
    ptr, ticket = live[label]
    ptr.check(ticket)
    ptr.probe()
    ptr.drop()
    del live[label]
    (done if use else dropped).append(label)


def scenario(api, mode):
    with ExitStack() as stack:
        dec = Decoder(api)
        stack.callback(dec.close)
        slots = {}
        for name in ("src", "reserve", "display"):
            frame = Frame(api)
            stack.callback(frame.cleanup)
            slots[name] = frame
        src, reserve, display = (slots[k] for k in ("src", "reserve", "display"))
        snapshots = {}

        def snap(key):
            snapshots[key] = {name: frame.probe() if frame.ticket is not None else None
                              for name, frame in slots.items()}

        decoded = []
        dec.picture(src, 1)
        decoded.append(1)
        snap("received")
        src.transfer(reserve, "ref")
        copy = src.clone()
        slots["copy"] = copy
        stack.callback(copy.cleanup)
        snap("shared")
        copy.writable_copy()
        snap("detached")
        src.drop()
        snap("source_released")
        codec_eof = False
        if mode != "prefix":
            dec.picture(src, 2)
            decoded.append(2)
        snap("before_move")
        reserve.transfer(display, "move")
        snap("moved")
        live = {"copy1": (copy, 1), "main1": (display, 1)}
        if mode != "prefix":
            src.transfer(reserve, "move")
            live["next2"] = (reserve, 2)
            dec.drain(src)
            codec_eof = True
        dec.close()
        snap("closed")
        retained = list(live)
        accepted, discarded = [], []
        for item in retained:
            use = mode == "full" or (mode == "abort_tail" and item != "copy1")
            dispose(live, accepted, discarded, item, use)
        snap("disposed")
        if mode == "full":
            verify_drain(codec_eof, live, discarded)
        for frame in slots.values():
            frame.free()
        return {"decoded": decoded, "codec_eof": codec_eof, "normal_drain": mode == "full",
                "retained": retained, "accepted": accepted, "discarded": discarded,
                "outstanding_at_close": len(retained), "live_after": list(live),
                "shells_freed": sum(not f.ptr.value for f in slots.values()),
                "versions": api.versions, "snapshots": snapshots,
                "input_sha256": [hashlib.sha256(pgm(i)).hexdigest() for i in decoded]}


def negative(api, name):
    if name in ("codec-eof-as-app-empty", "abort-as-drain", "prefix-as-drain"):
        mode = {"codec-eof-as-app-empty": "full", "abort-as-drain": "abort_tail",
                "prefix-as-drain": "prefix"}[name]
        r = scenario(api, mode)
        live = r["retained"] if name == "codec-eof-as-app-empty" else r["live_after"]
        verify_drain(r["codec_eof"], live, r["discarded"])
        return
    with ExitStack() as stack:
        a = Frame(api)
        stack.callback(a.cleanup)
        if name == "clone-empty":
            a.clone().cleanup()
            return
        if name == "freed-shell":
            a.free()
            a.probe()
            return
        b = Frame(api)
        stack.callback(b.cleanup)
        dec = Decoder(api)
        stack.callback(dec.close)
        dec.picture(a, 1)
        a.transfer(b, "ref")
        if name == "occupied-destination":
            a.transfer(b, "move")
        elif name == "stale-ticket":
            a.drop()
            dec.picture(a, 2)
            a.check(1)
        elif name == "released-borrow":
            token = a.borrow()
            native(a.borrow_probe(token)["ticket"] == 1, "BORROW_FIXTURE")
            a.drop()
            native(b.probe()["ticket"] == 1, "OTHER_OWNER")
            a.borrow_probe(token)
        elif name == "write-shared":
            a.require_writable()
        elif name == "stale-after-detach":
            token = b.borrow()
            native(b.borrow_probe(token)["ticket"] == 1, "DETACH_FIXTURE")
            b.writable_copy()
            native(b.probe()["ticket"] == 1 and b.probe()["writable"], "DETACHED_OWNER")
            b.borrow_probe(token)
        elif name == "borrow-cross-owner":
            native(a.epoch == b.epoch and a.ticket == b.ticket, "CROSS_OWNER_FIXTURE")
            b.borrow_probe(a.borrow())
        elif name == "double-dispose":
            live, done, dropped = {"main1": (b, 1)}, [], []
            dispose(live, done, dropped, "main1", True)
            dispose(live, done, dropped, "main1", False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence", action="store_true")
    g.add_argument("--reject", choices=NEGATIVES)
    args = p.parse_args()
    try:
        api = API()
    except (AttributeError, OSError, RuntimeError) as exc:
        p.exit(69, f"NATIVE UNAVAILABLE (not verified): {exc}\n")
    try:
        if args.evidence:
            modes = ("full", "abort_tail", "prefix")
            print(json.dumps({mode: scenario(api, mode) for mode in modes},
                             sort_keys=True, separators=(",", ":")))
            return 0
        try:
            negative(api, args.reject)
        except Invalid as exc:
            if str(exc) == NEGATIVES[args.reject]:
                print(f"REJECT {args.reject} {exc}")
                return 241 + tuple(NEGATIVES).index(args.reject)
            raise
        p.exit(1, f"UNEXPECTED ACCEPT {args.reject}\n")
    except (Invalid, RuntimeError, OSError) as exc:
        p.exit(70, f"EXPERIMENT ERROR {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
