from fractions import Fraction

UINT32 = (1 << 32) - 1

def project(w, h, metadata):
    if not all(type(n) is int and 0 < n < (1 << 31) for n in (w, h)):
        return "reject"
    shape = f"{w}x{h}"
    if metadata is None:
        return f"{shape}|aspect=1|extent=unknown"
    x, y, unit = metadata
    if not all(type(n) is int and 0 < n <= UINT32 for n in (x,y)) or unit not in (0, 1):
        return "reject"
    aspect = Fraction(y,x)
    extent = "unknown" if unit == 0 else f"{Fraction(1000*w,x)}x{Fraction(1000*h,y)}mm"
    return f"{shape}|aspect={aspect}|extent={extent}"

rows = [
    ((640,480,None),"640x480|aspect=1|extent=unknown"),
    ((640,480,(8000,4000,0)),"640x480|aspect=1/2|extent=unknown"),
    ((640,480,(8000,4000,1)),"640x480|aspect=1/2|extent=80x120mm"),
    ((640,480,(16000,8000,1)),"640x480|aspect=1/2|extent=40x60mm"),
    ((1,1,(3000,7000,1)),"1x1|aspect=7/3|extent=1/3x1/7mm"),
    ((800,600,(10000,10000,1)),"800x600|aspect=1|extent=80x60mm"),
    ((640,480,(0,4000,1)),"reject"),
    ((640,480,(8000,4000,2)),"reject"),
    ((0,480,None),"reject"),
    (((1<<31)-1,1,((1<<32)-1,1,1)), "2147483647x1|aspect=1/4294967295|extent=429496729400/858993459x1000mm"),
]
for i,(args,want) in enumerate(rows,1):
    got=project(*args)
    if got!=want:
        raise RuntimeError(f"row {i}: {got} != {want}")
    print(i,got)
