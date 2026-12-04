"""LV033. Native opaque packet calls on a bounded self-generated WAV (FFmpeg 6 ABI)."""
import argparse
from contextlib import ExitStack
import ctypes as C
import json
import os
from pathlib import Path
import tempfile
import wave

META = 13
EOF = -int.from_bytes(b"EOF ", "little")
NEGATIVES = {
    "empty-ref": "EMPTY_SOURCE",
    "occupied-destination": "OCCUPIED_DESTINATION",
    "stale-ticket": "STALE_TICKET",
    "cancelled-as-drain": "NO_EOF",
    "source-overwrite": "OCCUPIED_RECEIVER",
    "eof-with-tail": "TAIL_PENDING",
    "aborted-as-drain": "DISCARDED_TAIL",
    "already-freed": "SHELL_FREED",
}


class Reject(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise Reject(reason)


def native(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def bind(lib, name, result, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = result, args
    return f


class API:
    def __init__(self):
        fmt, codec, util = [C.CDLL(s) for s in
                            ("libavformat.so.60", "libavcodec.so.60", "libavutil.so.58")]
        ptr, pp = C.c_void_p, C.POINTER(C.c_void_p)
        s, i, z = C.c_char_p, C.c_int, C.c_size_t
        self.versions = [bind(lib, n, C.c_uint)() for lib, n in
                         ((fmt, "avformat_version"), (codec, "avcodec_version"),
                          (util, "avutil_version"))]
        native([n >> 16 for n in self.versions] == [60, 60, 58], "UNSUPPORTED_ABI")
        self.find = bind(fmt, "av_find_input_format", ptr, s)
        self.open_input = bind(fmt, "avformat_open_input", i, pp, s, ptr, pp)
        self.read_frame = bind(fmt, "av_read_frame", i, ptr, ptr)
        self.close_input = bind(fmt, "avformat_close_input", None, pp)
        self.dict_set = bind(util, "av_dict_set", i, pp, s, s, i)
        self.dict_free = bind(util, "av_dict_free", None, pp)
        bind(util, "av_log_set_level", None, i)(-8)
        self.alloc = bind(codec, "av_packet_alloc", ptr)
        self.free = bind(codec, "av_packet_free", None, pp)
        self.unref = bind(codec, "av_packet_unref", None, ptr)
        self.ref = bind(codec, "av_packet_ref", i, ptr, ptr)
        self.move = bind(codec, "av_packet_move_ref", None, ptr, ptr)
        self.new_side = bind(codec, "av_packet_new_side_data", ptr, ptr, i, z)
        self.get_side = bind(codec, "av_packet_get_side_data", ptr, ptr, i, C.POINTER(z))
        side_name = bind(codec, "av_packet_side_data_name", s, i)
        native(side_name(META) == b"Strings Metadata", "UNSUPPORTED_SIDE_ENUM")


def make_wav(path):
    samples = b"".join((i % 17 - 8).to_bytes(2, "little", signed=True)
                       for i in range(8192))
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        wav.writeframes(samples)


class Packet:
    def __init__(self, api):
        self.api = api
        self.ptr = C.c_void_p(api.alloc())
        native(self.ptr.value, "PACKET_ALLOC")
        self.ticket = None

    def alive(self):
        require(self.ptr.value, "SHELL_FREED")

    def marker(self, ticket):
        self.alive()
        require(self.ticket == ticket and ticket is not None, "STALE_TICKET")
        size = C.c_size_t()
        data = self.api.get_side(self.ptr, META, C.byref(size))
        native(data and size.value == 10, "SIDE_RANGE")
        b = C.string_at(data, size.value)
        native(b[:7] == b"ticket\x00" and b[-1:] == b"\x00", "SIDE_KEY")
        return b[7:9].decode("ascii")

    def set_marker(self, label, create):
        self.alive()
        require(self.ticket is not None, "EMPTY_SOURCE")
        b = b"ticket\x00" + label.encode("ascii") + b"\x00"
        native(len(b) == 10, "MARKER_LENGTH")
        size = C.c_size_t()
        if create:
            native(not self.api.get_side(self.ptr, META, C.byref(size)), "FIXTURE_SIDE_EXISTS")
            p = self.api.new_side(self.ptr, META, len(b))
        else:
            p = self.api.get_side(self.ptr, META, C.byref(size))
            native(size.value == len(b), "SIDE_RANGE")
        native(p, "SIDE_ALLOC")
        C.memmove(p, b, len(b))

    def tag_absent(self):
        self.alive()
        size = C.c_size_t()
        return not self.api.get_side(self.ptr, META, C.byref(size))

    def transfer(self, dst, handoff):
        self.alive()
        dst.alive()
        require(self.ticket is not None, "EMPTY_SOURCE")
        require(dst.ticket is None and dst is not self, "OCCUPIED_DESTINATION")
        ticket = self.ticket
        if handoff == "ref":
            native(self.api.ref(dst.ptr, self.ptr) == 0, "PACKET_REF")
        else:
            native(handoff == "move", "HANDOFF_KIND")
            self.api.move(dst.ptr, self.ptr)
            self.ticket = None
        dst.ticket = ticket

    def drop(self):
        self.alive()
        self.api.unref(self.ptr)
        self.ticket = None

    def free(self):
        self.alive()
        self.api.free(C.byref(self.ptr))
        self.ticket = None
        native(self.ptr.value is None, "FREE_NULL")

    def cleanup(self):
        if self.ptr.value:
            self.free()


class Source:
    def __init__(self, api, path):
        self.api = api
        self.ptr = C.c_void_p()
        self.eof = False
        self.issued = []
        fmt = api.find(b"wav")
        native(fmt, "WAV_DEMUXER")
        options = C.c_void_p()
        try:
            native(api.dict_set(C.byref(options), b"protocol_whitelist", b"file", 0) >= 0,
                   "DICT_SET")
            rc = api.open_input(C.byref(self.ptr), os.fsencode(path), fmt, C.byref(options))
            native(rc == 0 and self.ptr.value, f"OPEN_INPUT {rc}")
            native(options.value is None, "UNCONSUMED_OPTIONS")
        except BaseException:
            self.close()
            raise
        finally:
            api.dict_free(C.byref(options))

    def receive(self, slot):
        slot.alive()
        require(slot.ticket is None, "OCCUPIED_RECEIVER")
        native(self.ptr.value and not self.eof, "READ_POSITION")
        rc = self.api.read_frame(self.ptr, slot.ptr)
        if rc == EOF:
            self.eof = True
            native(slot.tag_absent(), "EOF_SIDE")
            return False
        native(rc == 0, f"READ_FRAME {rc}")
        ticket = 1 + len(self.issued)
        native(ticket <= 16, "FIXTURE_TOO_LONG")
        slot.ticket = ticket
        slot.set_marker(f"{ticket:02d}", create=True)
        self.issued.append(ticket)
        return True

    def close(self):
        if self.ptr.value:
            self.api.close_input(C.byref(self.ptr))
            native(self.ptr.value is None, "CLOSE_NULL")


def verify_drain(eof, depths, discarded):
    require(eof, "NO_EOF")
    require(not depths, "TAIL_PENDING")
    require(not discarded, "DISCARDED_TAIL")


def scenario(api, path, mode):
    with ExitStack() as stack:
        source = Source(api, path)
        stack.callback(source.close)
        shells = []
        for _ in range(3):
            slot = Packet(api)
            stack.callback(slot.cleanup)
            shells.append(slot)
        reader, *pool = shells
        queue, trace, accepted, discarded = [], [], [], []

        def mark(event, ticket=None, **detail):
            trace.append({"event": event, "ticket": ticket,
                          "queue": [p.ticket for p in queue], **detail})

        def finish(was_discarded):
            x = queue.pop(0)
            ticket = x.ticket
            marker = x.marker(ticket)
            native(marker == f"{ticket:02d}", "TAIL_IDENTITY")
            x.drop()
            native(x.tag_absent(), "UNREF_SIDE")
            (discarded if was_discarded else accepted).append(ticket)
            mark("discard" if was_discarded else "accept", ticket, marker=marker)

        while True:
            if mode == "prefix" and len(source.issued) == 2:
                mark("budget")
                break
            if len(queue) == len(pool):
                mark("backpressure")
                finish(False)
            if not source.receive(reader):
                mark("eof")
                break
            ticket = reader.ticket
            mark("read", ticket)
            dst = next(p for p in pool if p.ticket is None)
            how = "ref" if ticket % 2 else "move"
            reader.transfer(dst, how)
            independent = None
            if how == "ref":
                reader.set_marker("xx", create=False)
                independent = reader.marker(ticket) == "xx" and dst.marker(ticket) == f"{ticket:02d}"
                native(independent, "REF_SIDE_COPY")
                reader.drop()
            native(reader.ticket is None and reader.tag_absent(), "SOURCE_NOT_EMPTY")
            queue.append(dst)
            mark("enqueue", ticket, handoff=how, source_empty=True,
                 marker=dst.marker(ticket), copy_independent=independent)
        depth = len(queue)
        source.close()
        mark("close_input")
        while queue:
            finish(mode != "full")
        if mode == "full":
            verify_drain(source.eof, queue, discarded)
        for slot in shells:
            slot.free()
        return {"issued": source.issued, "accepted": accepted, "discarded": discarded,
                "eof": source.eof, "normal_drain": mode == "full", "depth_at_close": depth,
                "owner_shells_freed": sum(x.ptr.value is None for x in shells),
                "versions": api.versions, "trace": trace}


def negative(api, path, name):
    if name == "cancelled-as-drain":
        case = scenario(api, path, "prefix")
        verify_drain(case["eof"], [], case["discarded"])
    elif name == "eof-with-tail":
        case = scenario(api, path, "full")
        verify_drain(case["eof"], [case["depth_at_close"]] if case["depth_at_close"] else [], [])
    elif name == "aborted-as-drain":
        case = scenario(api, path, "eof_abort")
        verify_drain(case["eof"], [], case["discarded"])
    else:
        with ExitStack() as stack:
            src = Source(api, path)
            stack.callback(src.close)
            a = Packet(api)
            stack.callback(a.cleanup)
            b = Packet(api)
            stack.callback(b.cleanup)
            if name == "empty-ref":
                a.transfer(b, "ref")
            elif name == "already-freed":
                a.free()
                src.receive(a)
            else:
                native(src.receive(a), "MISSING_FIRST_PACKET")
                if name == "occupied-destination":
                    a.transfer(b, "ref")
                    a.transfer(b, "move")
                elif name == "source-overwrite":
                    src.receive(a)
                elif name == "stale-ticket":
                    old = a.ticket
                    a.drop()
                    native(src.receive(a) and a.marker(a.ticket) == "02", "MISSING_REUSE")
                    a.marker(old)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--evidence", action="store_true")
    group.add_argument("--reject", choices=NEGATIVES)
    args = parser.parse_args()
    try:
        api = API()
    except (OSError, AttributeError, RuntimeError) as exc:
        parser.exit(69, f"NATIVE UNAVAILABLE (not verified): {exc}\n")
    try:
        with tempfile.TemporaryDirectory(prefix="lv033-owned-") as temp:
            path = Path(temp) / "synthetic.wav"
            make_wav(path)
            if args.evidence:
                modes = ("full", "prefix", "eof_abort")
                print(json.dumps({m: scenario(api, path, m) for m in modes},
                                 sort_keys=True, separators=(",", ":")))
                return 0
            try:
                negative(api, path, args.reject)
            except Reject as exc:
                if str(exc) == NEGATIVES[args.reject]:
                    print(f"REJECT {args.reject} {exc}")
                    return 241 + tuple(NEGATIVES).index(args.reject)
                raise
            parser.exit(1, f"UNEXPECTED ACCEPT {args.reject}\n")
    except (Reject, OSError, RuntimeError, UnicodeError) as exc:
        parser.exit(70, f"EXPERIMENT ERROR {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
