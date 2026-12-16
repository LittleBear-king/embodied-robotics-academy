from itertools import product

VOCAB = tuple("".join(x) for n in range(3) for x in product("ab", repeat=n))


def valid_pair(record):
    if len(record)!=2 or any(type(x) is not str or set(x)-{"a","b"} for x in record):
        raise ValueError("bad classroom card")


def encode(record):
    valid_pair(record)
    return "".join(f"{len(x)}:{x}" for x in record)


def split_prefix(token):
    result = []
    for _ in range(2):
        head,sep,body = token.partition(":")
        if not sep or not head or any(x not in "0123456789" for x in head):
            raise ValueError("no canonical count")
        limit = int(head)
        if head != str(limit) or len(body)<limit:
            raise ValueError("bad span")
        result.append(body[:limit])
        token = body[limit:]
    if token:
        raise ValueError("trailing words")
    valid_pair(result)
    return tuple(result)


def encode_scan(record):
    valid_pair(record)
    glyphs = []
    for value in record:
        length = sum(1 for _ in value)
        glyphs.extend(str(length))
        glyphs.append(":")
        glyphs.extend(value)
    return "".join(glyphs)


def independent_parse(token):
    for i in range(len(token)+1):
        left,right = token[:i],token[i:]
        a_sep,b_sep = left.find(":"),right.find(":")
        if min(a_sep,b_sep)<1:
            continue
        a,b = left[a_sep+1:],right[b_sep+1:]
        if set(a+b)-{"a","b"}:
            continue
        if left[:a_sep]==str(len(a)) and right[:b_sep]==str(len(b)):
            return a,b
    raise ValueError("no valid paper split")


def require(ok,label):
    if not ok:
        raise RuntimeError(label)


def main():
    encoded = set()
    naive = set()
    for r in product(VOCAB,repeat=2):
        t = encode(r)
        require(t==encode_scan(r), "encode equivalence")
        require(split_prefix(t)==independent_parse(t)==r, "exact decode")
        encoded.add(t)
        naive.add("".join(r))
    require(len(encoded)==49 and len(naive)==31, "finite count")
    for r in [("",""),("a"*12,"b"),("a","bb"),("ab","b")]:
        t = encode(r)
        require(split_prefix(t)==independent_parse(t)==r, "worked records")
    require("a"+"bb"=="ab"+"b" and encode(("a","bb"))!=encode(("ab","b")), "collision contrast")
    for bad in ["01:a0:", "1:a1:", "1:a0:x", "a:a0:", "1:c0:"]:
        for f in (split_prefix,independent_parse):
            try:
                f(bad)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid caption accepted")
    print("PSE078 fictional records=49 framed tokens=49 naive tokens=31")
    print("worked=4 malformed=5 exact two-track roundtrip")


if __name__ == "__main__":
    main()
