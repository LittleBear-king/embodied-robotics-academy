"""LV034: bounded native send/receive on a self-generated MPEG-2 video stream."""
import argparse
from contextlib import ExitStack
import ctypes as C
import errno
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

SIZE = 16
N = 12
CUT = 5
AGAIN = -errno.EAGAIN
EOF = -int.from_bytes(b"EOF ", "little")
MODES = ("balanced", "burst", "no_flush", "prefix_drain")
NEGATIVES = {
    "drop-pending": "PENDING_PACKET",
    "retry-wrong-ticket": "RETRY_IDENTITY",
    "spin-same-ticket": "PROGRESS_REQUIRED",
    "dual-again": "DUAL_AGAIN",
    "double-null": "NULL_STAGE",
    "send-after-null": "SEND_STAGE",
    "source-eof-as-decoder-eof": "DECODER_EOF_STAGE",
    "no-tail": "FRAME_COUNT",
    "prefix-as-full": "SOURCE_NOT_EOF",
    "no-decoder-eof": "TAIL_NOT_CLOSED",
}


class Invalid(Exception):
    pass


def require(ok, why):
    if not ok:
        raise Invalid(why)


def native(ok, why):
    if not ok:
        raise RuntimeError(why)


def f(lib, name, ret, *args):
    api = getattr(lib, name)
    api.restype, api.argtypes = ret, args
    return api


class API:
    def __init__(self):
        fmt, codec, util = [C.CDLL(n) for n in
                            ("libavformat.so.60", "libavcodec.so.60", "libavutil.so.58")]
        p, pp, i, s = C.c_void_p, C.POINTER(C.c_void_p), C.c_int, C.c_char_p
        self.versions = [f(lib, name, C.c_uint)() for lib, name in
                         ((fmt, "avformat_version"), (codec, "avcodec_version"),
                          (util, "avutil_version"))]
        native([v >> 16 for v in self.versions] == [60, 60, 58], "UNSUPPORTED_ABI")
        self.find_format = f(fmt, "av_find_input_format", p, s)
        self.open_input = f(fmt, "avformat_open_input", i, pp, s, p, pp)
        self.close_input = f(fmt, "avformat_close_input", None, pp)
        self.read_packet = f(fmt, "av_read_frame", i, p, p)
        self.decoder = f(codec, "avcodec_find_decoder_by_name", p, s)
        self.alloc_ctx = f(codec, "avcodec_alloc_context3", p, p)
        self.open_ctx = f(codec, "avcodec_open2", i, p, p, pp)
        self.free_ctx = f(codec, "avcodec_free_context", None, pp)
        self.send = f(codec, "avcodec_send_packet", i, p, p)
        self.receive = f(codec, "avcodec_receive_frame", i, p, p)
        self.alloc_packet = f(codec, "av_packet_alloc", p)
        self.unref_packet = f(codec, "av_packet_unref", None, p)
        self.free_packet = f(codec, "av_packet_free", None, pp)
        self.alloc_frame = f(util, "av_frame_alloc", p)
        self.unref_frame = f(util, "av_frame_unref", None, p)
        self.free_frame = f(util, "av_frame_free", None, pp)
        self.dict_set = f(util, "av_dict_set", i, pp, s, s, i)
        self.dict_free = f(util, "av_dict_free", None, pp)
        self.set_option = f(util, "av_opt_set_int", i, p, s, C.c_int64, i)
        f(util, "av_log_set_level", None, i)(-8)


def make_fixture(exe, path):
    (path / "grid.gray").write_bytes(bytes(
        32 + (x * 5 + y * 3 + tick * 11) % 180
        for tick in range(N) for y in range(SIZE) for x in range(SIZE)
    ))
    cmd = [exe, "-nostdin", "-hide_banner", "-v", "error", "-protocol_whitelist", "file",
           "-f", "rawvideo", "-pixel_format", "gray", "-video_size", "16x16", "-framerate", "25",
           "-i", "grid.gray", "-map", "0:v:0", "-threads", "1", "-c:v", "mpeg2video",
           "-pix_fmt", "yuv420p", "-bf", "2", "-g", "12", "-q:v", "4", "-flags:v", "+bitexact",
           "-f", "mpeg2video", "owned.m2v"]
    p = subprocess.run(cmd, cwd=path, capture_output=True, timeout=10, stdin=subprocess.DEVNULL,
                       env=dict(os.environ, LC_ALL="C"), check=False)
    native(p.returncode == 0 and not p.stderr.strip(),
           "ENCODE_FIXTURE " + p.stderr.decode(errors="replace"))
    encoded = path / "owned.m2v"
    native(0 < encoded.stat().st_size <= 32768, "FIXTURE_SIZE")
    return encoded


def execute(api, filename, mode):
    trace = []
    ticket = 0
    pictures = 0

    def mark(op, **info):
        trace.append({"op": op, **info})

    def drain(ctx, frame, *, finishing):
        nonlocal pictures
        before = pictures
        for _ in range(N + 2):
            ret = api.receive(ctx, frame)
            if ret == 0:
                pictures += 1
                native(pictures <= N, "TOO_MANY_PICTURES")
                mark("receive", ret="OK", picture=pictures)
                api.unref_frame(frame)
            elif ret == AGAIN:
                native(not finishing, "AGAIN_AFTER_ACCEPTED_NULL")
                mark("receive", ret="AGAIN")
                return pictures - before
            elif ret == EOF:
                native(finishing, "EARLY_DECODER_EOF")
                mark("receive", ret="EOF")
                return pictures - before
            else:
                raise RuntimeError(f"RECEIVE {ret}")
        raise RuntimeError("UNBOUNDED_RECEIVE")

    with ExitStack() as stack:
        src = C.c_void_p()
        dictionary = C.c_void_p()
        stack.callback(api.close_input, C.byref(src))
        stack.callback(api.dict_free, C.byref(dictionary))
        fmt = api.find_format(b"mpegvideo")
        native(fmt, "MPEGVIDEO_DEMUXER")
        native(api.dict_set(C.byref(dictionary), b"protocol_whitelist", b"file", 0) == 0,
               "LOCAL_PROTOCOL_OPTION")
        ret = api.open_input(C.byref(src), os.fsencode(filename), fmt, C.byref(dictionary))
        native(ret == 0 and src.value and not dictionary.value, f"OPEN_INPUT {ret}")
        decoder = api.decoder(b"mpeg2video")
        native(decoder, "MPEG2VIDEO_DECODER")
        ctx = C.c_void_p(api.alloc_ctx(decoder))
        native(ctx.value, "CONTEXT_ALLOC")
        stack.callback(api.free_ctx, C.byref(ctx))
        native(api.set_option(ctx, b"threads", 1, 0) == 0, "THREAD_OPTION")
        native(api.open_ctx(ctx, decoder, None) == 0, "OPEN_CODEC")
        packet = C.c_void_p(api.alloc_packet())
        native(packet.value, "PACKET_ALLOC")
        stack.callback(api.free_packet, C.byref(packet))
        frame = C.c_void_p(api.alloc_frame())
        native(frame.value, "FRAME_ALLOC")
        stack.callback(api.free_frame, C.byref(frame))
        while True:
            if mode == "prefix_drain" and ticket == CUT:
                mark("cut")
                break
            ret = api.read_packet(src, packet)
            if ret == EOF:
                mark("source_eof")
                break
            native(ret == 0, f"READ_PACKET {ret}")
            ticket += 1
            native(ticket <= N, "TOO_MANY_PACKETS")
            mark("read", ticket=ticket)
            for _ in range(N + 1):
                ret = api.send(ctx, packet)
                if ret == 0:
                    mark("send", ticket=ticket, ret="OK")
                    api.unref_packet(packet)
                    break
                native(ret == AGAIN, f"SEND {ret}")
                mark("send", ticket=ticket, ret="AGAIN")
                native(drain(ctx, frame, finishing=False) > 0, "NO_DECODER_PROGRESS")
                # Nothing touches or clears this source packet until send succeeds.
            else:
                raise RuntimeError("UNBOUNDED_SEND")
            if mode != "burst":
                drain(ctx, frame, finishing=False)
        # Exhaust output available in feeding mode, so NULL need not compete with it.
        drain(ctx, frame, finishing=False)
        if mode != "no_flush":
            ret = api.send(ctx, None)
            native(ret == 0, f"SEND_NULL {ret}")
            mark("null", ret="OK")
            drain(ctx, frame, finishing=True)
    return trace


def audit(trace, *, complete):
    pending = None
    issued = []
    admitted = []
    blocked = moved = False
    source_eof = cut = flushing = decoder_eof = False
    before = tail = send_again = 0
    for ev in trace:
        op = ev["op"]
        if op == "read":
            require(not source_eof and not cut and not flushing, "READ_STAGE")
            require(pending is None, "PENDING_PACKET")
            pending = ev["ticket"]
            require(pending == len(issued) + 1, "READ_IDENTITY")
            issued.append(pending)
        elif op == "send":
            require(not flushing and not decoder_eof and not source_eof and not cut, "SEND_STAGE")
            require(pending is not None and pending == ev["ticket"], "RETRY_IDENTITY")
            require(not blocked or moved, "PROGRESS_REQUIRED")
            if ev["ret"] == "AGAIN":
                send_again += 1
                blocked, moved = True, False
            else:
                require(ev["ret"] == "OK", "SEND_STATUS")
                admitted.append(pending)
                pending = None
                blocked = moved = False
        elif op == "receive":
            require(not decoder_eof, "RECEIVE_AFTER_EOF")
            if ev["ret"] == "OK":
                require(ev["picture"] == before + tail + 1, "PICTURE_ORDINAL")
                if flushing:
                    tail += 1
                else:
                    before += 1
                moved = True
            elif ev["ret"] == "AGAIN":
                require(not flushing, "AGAIN_AFTER_NULL")
                require(not blocked or moved, "DUAL_AGAIN")
            else:
                require(ev["ret"] == "EOF" and flushing, "DECODER_EOF_STAGE")
                decoder_eof = True
        elif op in ("source_eof", "cut"):
            require(not source_eof and not cut and not flushing and pending is None,
                    "SOURCE_BOUNDARY")
            source_eof, cut = op == "source_eof", op == "cut"
        elif op == "null":
            require(not flushing and not decoder_eof and pending is None and
                    (source_eof or cut) and ev["ret"] == "OK", "NULL_STAGE")
            flushing = True
        else:
            raise Invalid("UNKNOWN_EVENT")
    normal = (source_eof and flushing and decoder_eof
              and admitted == issued and len(admitted) == N and before + tail == N)
    if complete:
        require(source_eof, "SOURCE_NOT_EOF")
        require(flushing and decoder_eof, "TAIL_NOT_CLOSED")
        require(admitted == issued and len(admitted) == N and before + tail == N, "FRAME_COUNT")
    return {"source_eof": source_eof, "decoder_eof": decoder_eof, "null_accepted": flushing,
            "before_flush": before, "tail": tail, "send_again": send_again,
            "normal_drain": normal, "trace": trace}


def negative(api, filename, name):
    if name == "prefix-as-full":
        return audit(execute(api, filename, "prefix_drain"), complete=True)
    recovery_negatives = ("drop-pending", "retry-wrong-ticket", "spin-same-ticket", "dual-again")
    trace = execute(api, filename, "burst" if name in recovery_negatives else "balanced")
    if name in recovery_negatives:
        i = next(i for i, e in enumerate(trace) if e["op"] == "send" and e["ret"] == "AGAIN")
        ticket = trace[i]["ticket"]
        if name == "drop-pending":
            trace.insert(i+1, {"op": "read", "ticket": ticket+1})
        elif name == "retry-wrong-ticket":
            j = next(j for j in range(i+1, len(trace)) if trace[j]["op"] == "send")
            trace[j]["ticket"] = ticket+1
        elif name == "spin-same-ticket":
            trace.insert(i+1, dict(trace[i]))
        else:
            native(trace[i+1]["op"] == "receive" and trace[i+1]["ret"] == "OK", "BASE_PROGRESS")
            trace[i+1] = {"op": "receive", "ret": "AGAIN"}
    else:
        i = next(i for i, e in enumerate(trace) if e["op"] == "null")
        if name == "double-null":
            trace.insert(i+1, dict(trace[i]))
        elif name == "send-after-null":
            trace.insert(i+1, {"op": "send", "ticket": N, "ret": "OK"})
        elif name == "source-eof-as-decoder-eof":
            trace.insert(i, {"op": "receive", "ret": "EOF"})
        elif name == "no-tail":
            j = next(j for j in range(i+1, len(trace)) if trace[j]["ret"] == "OK")
            del trace[j]
        elif name == "no-decoder-eof":
            native(trace[-1] == {"op": "receive", "ret": "EOF"}, "BASE_EOF")
            trace.pop()
    return audit(trace, complete=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--evidence", action="store_true")
    group.add_argument("--reject", choices=NEGATIVES)
    args = p.parse_args()
    exe = shutil.which("ffmpeg")
    try:
        native(exe, "FFmpeg encoder CLI not installed")
        api = API()
    except (OSError, AttributeError, RuntimeError) as exc:
        p.exit(69, f"NATIVE UNAVAILABLE (not verified): {exc}\n")
    try:
        with tempfile.TemporaryDirectory(prefix="lv034-owned-") as dirname:
            filename = make_fixture(str(Path(exe).resolve()), Path(dirname))
            if args.evidence:
                digest = hashlib.sha256(filename.read_bytes()).hexdigest()
                result = {mode: {**audit(execute(api, filename, mode),
                                          complete=mode in ("balanced", "burst")),
                                 "encoded_sha256": digest, "versions": api.versions}
                          for mode in MODES}
                print(json.dumps(result, sort_keys=True, separators=(",", ":")))
                return 0
            try:
                negative(api, filename, args.reject)
            except Invalid as exc:
                if str(exc) == NEGATIVES[args.reject]:
                    print(f"REJECT {args.reject} {exc}")
                    return 241 + tuple(NEGATIVES).index(args.reject)
                raise
            p.exit(1, f"UNEXPECTED ACCEPT {args.reject}\n")
    except (Invalid, OSError, RuntimeError, StopIteration, subprocess.TimeoutExpired) as exc:
        p.exit(70, f"EXPERIMENT ERROR {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
