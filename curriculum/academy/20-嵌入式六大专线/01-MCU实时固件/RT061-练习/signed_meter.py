"""Pure paper integer interpretation. No hardware, frames, files, or network."""
from itertools import product
import sys

M=65536


def signed_code(word):
    if not 0<=word<M:
        raise ValueError("outside the wire encoding")
    return word if word<M//2 else word-M


def independent(word):
    return int.from_bytes(word.to_bytes(2,"little"),"little",signed=True)


def common32(value, threshold):
    # Assumed C data model: signed and unsigned 32-bit int of equal rank.
    # Python % explicitly projects the signed operand into the unsigned domain.
    return value%(1<<32) < threshold


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


def main():
    anchors=((0,0),(1,1),(32767,32767),(32768,-32768),
             (65535,-1),(65529,-7),(65280,-256))
    for raw,want in anchors:
        check(signed_code(raw),want)
        check(independent(raw),want)
    for raw in range(M):
        val=signed_code(raw)
        check(val,independent(raw))
        check(val%M,raw)
    n=0
    for v,t in product((-32768,-7,-1,0,1,32767), (0,1,6,32768,65536,2**32-1)):
        mapped = v if v>=0 else ((1<<32)-1)^(-v-1)
        check(common32(v,t),mapped<t)
        # Mathematical direction when threshold is guaranteed to be nonnegative.
        check(v<t, (v<0) or (v>=0 and v<t))
        n+=1
    check((signed_code(65529)<6,common32(-7,6),65529<6),(True,False,False))
    print(f"7 fixed words; {M} byte-oracle decodings; {n} comparison pairs")
    if "report" in sys.argv:
        for raw,want in anchors:
            print(raw,want)
        print("negative < positive:",True,common32(-7,6),65529<6)


if __name__=="__main__":
    main()
