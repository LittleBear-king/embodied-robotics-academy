"""Pure synthetic linkage: bytes, asserted linker label, and config."""
from dataclasses import dataclass
from hashlib import sha256

@dataclass(frozen=True)
class Manifest:
    target: str
    artifact: str
    link: str
    config: str

def digest(blob):
    return sha256(blob).hexdigest()

def canonical(config):
    if type(config) is not tuple:
        raise ValueError("immutable pairs required")
    values = {}
    rules = {"mode":("quiet","detail"),"quota":("one","two")}
    for pair in config:
        if type(pair) is not tuple or len(pair) != 2:
            raise ValueError("bad pair")
        key,value = pair
        if (type(key) is not str or type(value) is not str or key not in rules
                or value not in rules[key] or key in values):
            raise ValueError("encoding contract violated")
        values[key] = value
    if set(values) != set(rules):
        raise ValueError("incomplete canonical configuration")
    return "".join(f"{key}={values[key]}\n" for key in sorted(values)).encode("ascii")

def audit(target, ref, artifact, link, config):
    if type(ref) is not Manifest or type(target) is not str or not target or ref.target != target:
        raise ValueError("wrong target identity")
    for text in (ref.artifact, ref.config):
        if type(text) is not str or len(text) != 64 or any(x not in "0123456789abcdef" for x in text):
            raise ValueError("invalid reference digest")
    if type(ref.link) is not str or not ref.link:
        raise ValueError("invalid reference link label")
    if artifact is not None and type(artifact) is not bytes:
        raise ValueError("expected explicit byte range")
    if link is not None and (type(link) is not str or not link):
        raise ValueError("invalid link label")
    observed = (None if artifact is None else digest(artifact), link,
                None if config is None else digest(canonical(config)))
    wanted = (ref.artifact, ref.link, ref.config)
    matches = tuple("missing" if u is None else "match" if u == v else "different"
                    for u,v in zip(observed,wanted))
    result = "piece_mismatch" if "different" in matches else (
        "await_evidence" if "missing" in matches else "paper_trace_matches")
    return result, matches
