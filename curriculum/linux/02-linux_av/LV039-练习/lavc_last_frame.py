"""LV039: in-memory legal 16x16 YUV420P -> MPEG-2 -> verified picture markers."""
import argparse
from contextlib import ExitStack
import ctypes as C
import errno
import hashlib
import json
import platform
import sys

N, W, H = 12, 16, 16
EOF = -int.from_bytes(b"EOF ", "little")
AGAIN = -errno.EAGAIN
PADDING = 64
PTR = C.c_void_p
MODES = ("full","no_encoder_flush","first_tail_only","no_decoder_flush","prefix")
NEGATIVES = {
    "source-as-encoder-end": "ENCODER_EOF_MISSING",
    "first-tail-as-end": "ENCODER_EOF_MISSING",
    "encoder-as-decoder-end": "DECODER_EOF_MISSING",
    "prefix-as-complete": "SOURCE_PREFIX",
    "duplicate-last-identity": "PICTURE_IDENTITY",
    "last-packet-as-frame": "PICTURE_WITNESS",
    "null-twice": "ENCODER_NULL_ORDER",
    "upstream-close-as-eof": "ENCODER_EOF_ORDER",
    "borrowed-row-payload": "PLANE_WINDOW",
    "frame-after-end": "PICTURE_AFTER_EOF",
}


class Bad(Exception):
    pass


def require(ok, why):
    if not ok:
        raise Bad(why)


def native(ok, why):
    if not ok:
        raise RuntimeError(why)


# Public prefix from FFmpeg 6.1 libavutil/frame.h, never used as an allocation.
class FrameHead(C.Structure):
    _fields_ = [("data", PTR*8), ("linesize", C.c_int*8), ("extended_data", PTR),
                ("width", C.c_int), ("height", C.c_int),
                ("nb_samples", C.c_int), ("format", C.c_int)]


# Public fields from FFmpeg 6.1 libavutil/buffer.h; returned by a live frame.
class BufferRef(C.Structure):
    _fields_ = [("buffer", PTR), ("data", PTR), ("size", C.c_size_t)]


def f(lib, label, ret, *args):
    m = getattr(lib, label)
    m.restype, m.argtypes = ret, args
    return m


def window(offset, stride, span):
    require(0 <= offset and W <= stride <= 32768 and
            offset + (H-1)*stride + W <= span, "PLANE_WINDOW")


def image(i):
    return bytes([32 + 14*i])*(W*H) + bytes([128])*(W*H//2)


class API:
    def __init__(self):
        codec, util = [C.CDLL(n) for n in ("libavcodec.so.60","libavutil.so.58")]
        pp, i, p, s = C.POINTER(PTR), C.c_int, PTR, C.c_char_p
        self.versions = [f(l,k,C.c_uint)() for l,k in
                         ((codec,"avcodec_version"),(util,"avutil_version"))]
        native(sys.platform == "linux" and platform.machine()=="x86_64" and
               sys.byteorder == "little" and
               C.sizeof(PTR) == C.sizeof(C.c_size_t) == 8 and C.sizeof(C.c_int) == 4 and
               self.versions == [3940198, 3808612] and FrameHead.width.offset == 104 and
               BufferRef.size.offset == 16, "UNVERIFIED_PUBLIC_STRUCT_ABI")
        self.find_encoder = f(codec,"avcodec_find_encoder_by_name",p,s)
        self.find_decoder = f(codec,"avcodec_find_decoder_by_name",p,s)
        self.alloc_ctx = f(codec,"avcodec_alloc_context3",p,p)
        self.open = f(codec,"avcodec_open2",i,p,p,pp)
        self.free_ctx = f(codec,"avcodec_free_context",None,pp)
        self.send_frame = f(codec,"avcodec_send_frame",i,p,p)
        self.get_packet = f(codec,"avcodec_receive_packet",i,p,p)
        self.send_packet = f(codec,"avcodec_send_packet",i,p,p)
        self.get_frame = f(codec,"avcodec_receive_frame",i,p,p)
        self.alloc_packet = f(codec,"av_packet_alloc",p)
        self.free_packet = f(codec,"av_packet_free",None,pp)
        self.drop_packet = f(codec,"av_packet_unref",None,p)
        self.from_data = f(codec,"av_packet_from_data",i,p,p,i)
        self.alloc_frame = f(util,"av_frame_alloc",p)
        self.free_frame = f(util,"av_frame_free",None,pp)
        self.drop_frame = f(util,"av_frame_unref",None,p)
        self.mallocz = f(util,"av_mallocz",p,C.c_size_t)
        self.free_raw = f(util,"av_free",None,p)
        self.set = f(util,"av_opt_set",i,p,s,s,i)
        self.get_plane = f(util,"av_frame_get_plane_buffer",p,p,i)
        self.pix = f(util,"av_get_pix_fmt",i,s)(b"yuv420p")
        native(self.pix >= 0, "YUV420P_FORMAT")
        f(util,"av_log_set_level",None,i)(-8)

    def context(self, stack, which, name, options):
        kind = (self.find_encoder if which == "enc" else self.find_decoder)(name)
        native(kind, f"CODEC_{name}")
        ctx = PTR(self.alloc_ctx(kind))
        native(ctx.value, "ALLOC_CODEC")
        stack.callback(self.free_ctx, C.byref(ctx))
        for k,v in ((b"threads",b"1"),*options):
            native(self.set(ctx,k,v,0)==0, f"SET_{k}")
        native(self.open(ctx,kind,None)==0, f"OPEN_{name}")
        return ctx

    def shell(self, stack, packet):
        p = PTR((self.alloc_packet if packet else self.alloc_frame)())
        native(p.value, "ALLOC_SHELL")
        stack.callback(self.free_packet if packet else self.free_frame, C.byref(p))
        return p

    def marker(self, frame):
        # Use only while a successfully received frame is owned; no pointer escapes.
        head = FrameHead.from_address(frame.value)
        native((head.width,head.height,head.format)==(W,H,self.pix), "PICTURE_LAYOUT")
        borrowed = self.get_plane(frame,0)
        native(borrowed, "LUMA_BUFFER")
        ref = BufferRef.from_address(borrowed)
        base, point, span, stride = ref.data, head.data[0], ref.size, head.linesize[0]
        native(base and point and 0 < span <= (1<<24), "LUMA_STORAGE")
        window(point-base, stride, span)
        b = b"".join(C.string_at(point+y*stride,W) for y in range(H))
        level = (sum(b)+len(b)//2)//len(b)
        i = (level-32+7)//14
        native(0 <= i < N and max(abs(x-(32+14*i)) for x in b)<=3, "PICTURE_MARKER")
        return i,level


def execute(api, mode):
    steps = []
    feed_packets = tail_packets = 0
    out = []
    source_count = 7 if mode == "prefix" else N
    encoder_null = decoder_null = False

    def emit(op, **fields):
        steps.append({"op":op,**fields})

    with ExitStack() as stack:
        fmt=((b"video_size",b"16x16"),(b"pixel_format",b"yuv420p"),
             (b"time_base",b"1/25"))
        raw = api.context(stack,"dec",b"rawvideo",fmt)
        enc = api.context(stack,"enc",b"mpeg2video",fmt+((b"g",b"12"),(b"bf",b"2")))
        dec = api.context(stack,"dec",b"mpeg2video",())
        raw_pkt = api.shell(stack,True)
        raw_frame = api.shell(stack,False)
        enc_pkt = api.shell(stack,True)
        out_frame = api.shell(stack,False)

        def pull_decoder(expect_eof):
            for _ in range(N+2):
                rc = api.get_frame(dec,out_frame)
                if rc == 0:
                    identity, level = api.marker(out_frame)
                    phase = "decoder-tail" if decoder_null else "encoder-tail" if encoder_null else "feed"
                    emit("picture", identity=identity, level=level, phase=phase, proof="luma")
                    out.append(identity)
                    api.drop_frame(out_frame)
                elif rc == AGAIN:
                    native(not expect_eof, "AGAIN_AFTER_DECODER_NULL")
                    return
                elif rc == EOF:
                    native(expect_eof, "EARLY_DECODER_EOF")
                    emit("decoder_eof")
                    return
                else:
                    raise RuntimeError(f"RECEIVE_PICTURE {rc}")
            raise RuntimeError("DECODE_BOUND")

        def pull_encoder(expect_eof, limit=None):
            nonlocal feed_packets,tail_packets
            for k in range(N+2):
                if limit is not None and k==limit:
                    return
                rc = api.get_packet(enc,enc_pkt)
                if rc == 0:
                    emit("packet",ordinal=feed_packets+tail_packets,
                         phase="encoder-tail" if encoder_null else "feed")
                    if encoder_null:
                        tail_packets+=1
                    else:
                        feed_packets+=1
                    native(api.send_packet(dec,enc_pkt)==0, "SEND_CODED_PACKET")
                    api.drop_packet(enc_pkt)
                    pull_decoder(False)
                elif rc == AGAIN:
                    native(not expect_eof, "AGAIN_AFTER_ENCODER_NULL")
                    return
                elif rc == EOF:
                    native(expect_eof, "EARLY_ENCODER_EOF")
                    emit("encoder_eof")
                    return
                else:
                    raise RuntimeError(f"RECEIVE_PACKET {rc}")
            raise RuntimeError("ENCODE_BOUND")

        for i in range(source_count):
            data = image(i)
            ptr = api.mallocz(len(data)+PADDING)
            native(ptr, "PADDED_INPUT")
            C.memmove(ptr,data,len(data))
            rc = api.from_data(raw_pkt,ptr,len(data))
            if rc < 0:
                api.free_raw(ptr)
                raise RuntimeError(f"PACKET_FROM_DATA {rc}")
            native(api.send_packet(raw,raw_pkt)==0,"SEND_RAW")
            api.drop_packet(raw_pkt)
            native(api.get_frame(raw,raw_frame)==0,"RAW_FRAME")
            native(api.marker(raw_frame)==(i,32+14*i),"INPUT_MARKER")
            native(api.send_frame(enc,raw_frame)==0,"SEND_ENCODER")
            api.drop_frame(raw_frame)
            emit("input",identity=i)
            pull_encoder(False)
        emit("source_stop",count=source_count)
        if mode!="no_encoder_flush":
            native(api.send_frame(enc,None)==0,"ENCODER_NULL")
            encoder_null = True
            emit("encoder_null")
            pull_encoder(True,limit=1 if mode=="first_tail_only" else None)
        if mode!="no_decoder_flush":
            native(api.send_packet(dec,None)==0,"DECODER_NULL")
            decoder_null = True
            emit("decoder_null")
            pull_decoder(True)
    native(all(h.value is None for h in (raw,enc,dec,raw_pkt,raw_frame,enc_pkt,out_frame)),
           "OWNER_RELEASE")
    emit("released")
    return steps


def audit(steps, *, complete):
    input_ids, frames = [], []
    stopped = enc_null = enc_eof = dec_null = dec_eof = released = False
    feed = tail = 0
    for x in steps:
        op = x["op"]
        require(not released,"AFTER_RELEASE")
        if op=="input":
            require(not stopped and x["identity"]==len(input_ids),"INPUT_IDENTITY")
            input_ids.append(x["identity"])
        elif op=="source_stop":
            require(not stopped and x["count"]==len(input_ids),"SOURCE_STOP")
            stopped = True
        elif op=="encoder_null":
            require(stopped and not enc_null and not dec_null,"ENCODER_NULL_ORDER")
            enc_null = True
        elif op=="packet":
            require(not enc_eof and not dec_null and x["ordinal"]==feed+tail,"PACKET_ORDER")
            require(x["phase"]==("encoder-tail" if enc_null else "feed"),"PACKET_PHASE")
            if enc_null:
                tail+=1
            else:
                feed+=1
        elif op=="encoder_eof":
            require(enc_null and not enc_eof and not dec_null,"ENCODER_EOF_ORDER")
            enc_eof=True
        elif op=="decoder_null":
            require(stopped and not dec_null,"DECODER_NULL_ORDER")
            dec_null=True
        elif op=="picture":
            require(not dec_eof,"PICTURE_AFTER_EOF")
            require(x["proof"]=="luma","PICTURE_WITNESS")
            require(x["identity"] in input_ids and
                    (not frames or x["identity"]>frames[-1]),"PICTURE_IDENTITY")
            require(abs(x["level"]-(32+14*x["identity"]))<=3,"PICTURE_WITNESS")
            expected = "decoder-tail" if dec_null else "encoder-tail" if enc_null else "feed"
            require(x["phase"]==expected,"PICTURE_PHASE")
            frames.append(x["identity"])
        elif op=="decoder_eof":
            require(dec_null and not dec_eof,"DECODER_EOF_ORDER")
            dec_eof=True
        elif op=="released":
            released=True
        else:
            raise Bad("UNKNOWN_OP")
    require(released,"NO_CLOSE")
    if complete:
        require(len(input_ids)==N,"SOURCE_PREFIX")
        require(enc_eof,"ENCODER_EOF_MISSING")
        require(dec_eof,"DECODER_EOF_MISSING")
        require(frames==list(range(N)),"PICTURE_IDENTITY")
    return {"encoder_eof":enc_eof,"decoder_eof":dec_eof,"frames":frames,
            "feed_packets":feed,"tail_packets":tail,
            "last_recovered":frames[-1] if frames else None,
            "frames_before_encoder_null":[x["identity"] for x in steps
                                            if x["op"]=="picture" and x["phase"]=="feed"],
            "frames_after_decoder_null":[x["identity"] for x in steps
                                            if x["op"]=="picture" and x["phase"]=="decoder-tail"],
            "normal_complete":len(input_ids)==N and enc_eof and dec_eof and frames==list(range(N)),
            "source_count":len(input_ids),"steps":steps}


def negative(api,name):
    if name=="borrowed-row-payload":
        return window(0,64,64)
    modes={"source-as-encoder-end":"no_encoder_flush","first-tail-as-end":"first_tail_only",
           "encoder-as-decoder-end":"no_decoder_flush","prefix-as-complete":"prefix"}
    steps=execute(api,modes.get(name,"full"))
    pictures=[x for x in steps if x["op"]=="picture"]
    if name=="duplicate-last-identity":
        pictures[-1]["identity"]=pictures[-2]["identity"]
    elif name=="last-packet-as-frame":
        pictures[-1]["proof"]="packet"
    elif name=="null-twice":
        i=next(i for i,x in enumerate(steps) if x["op"]=="encoder_null")
        steps.insert(i+1,{"op":"encoder_null"})
    elif name=="upstream-close-as-eof":
        i=next(i for i,x in enumerate(steps) if x["op"]=="source_stop")
        steps.insert(i+1,{"op":"encoder_eof"})
    elif name=="frame-after-end":
        steps.insert(-1,dict(pictures[-1]))
    return audit(steps,complete=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--reject",choices=NEGATIVES)
    opts=p.parse_args()
    try:
        api=API()
    except (AttributeError,OSError,RuntimeError) as exc:
        p.exit(69,f"NATIVE UNAVAILABLE (not verified): {exc}\n")
    try:
        if opts.evidence:
            digest=hashlib.sha256(b"".join(image(i) for i in range(N))).hexdigest()
            result={m:{**audit(execute(api,m),complete=m=="full"),"versions":api.versions,
                       "same_input_sha256":digest} for m in MODES}
            for report in result.values():
                accepted = [x["identity"] for x in report["steps"] if x["op"]=="input"]
                report["actual_input_sha256"] = hashlib.sha256(
                    b"".join(image(i) for i in accepted)).hexdigest()
            print(json.dumps(result,sort_keys=True,separators=(",",":")))
            return 0
        try:
            negative(api,opts.reject)
        except Bad as exc:
            if str(exc)==NEGATIVES[opts.reject]:
                print(f"REJECT {opts.reject} {exc}")
                return 241+tuple(NEGATIVES).index(opts.reject)
            raise
        p.exit(1,f"UNEXPECTED ACCEPT {opts.reject}\n")
    except (Bad,RuntimeError,OSError,StopIteration) as exc:
        p.exit(70,f"EXPERIMENT ERROR {exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
