"""Fictional topology and return-drop proxy only; no hardware or EMC claim."""
from dataclasses import dataclass
from fractions import Fraction as F
from pathlib import Path


@dataclass(frozen=True)
class Edge:
    name: str
    start: str
    end: str
    current_A: F


def balances(edges, required_nodes):
    net = dict.fromkeys(required_nodes, F(0))
    names = set()
    for e in edges:
        if e.name in names or e.start == e.end or not {e.start, e.end} <= net.keys():
            raise ValueError("unknown or ambiguous paper edge")
        names.add(e.name)
        net[e.start] -= e.current_A
        net[e.end] += e.current_A
    return net


def cases(shared=True):
    power = [Edge("feed-A", "B+", "P", F(4)), Edge("return-A", "P", "M", F(4))]
    signal = [Edge("feed-B", "B+", "S", F(1, 2)),
              Edge("return-B", "S", "M" if shared else "B-", F(1, 2))]
    back = Edge("return-shared" if shared else "return-power", "M", "B-",
                F(9, 2) if shared else F(4))
    source = Edge("model-source", "B-", "B+", F(9, 2))
    return tuple(power + signal + [back, source])


def added_signal_drop_mV(shared, before_A, after_A, delta_us, r_mohm, l_nH):
    if delta_us <= 0 or r_mohm < 0 or l_nH < 0:
        raise ValueError("invalid fictional segment parameters")
    change_A = after_A - before_A
    return change_A * (r_mohm + l_nH / delta_us) if shared else F(0)


def render():
    path = Path(__file__).with_name("回流示意.svg")
    diagram = """<svg xmlns="http://www.w3.org/2000/svg" width="750" height="340" viewBox="0 0 750 340">
<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#334155"/></marker></defs>
<rect width="750" height="340" fill="#f8fafc"/><g font-size="18" font-family="sans-serif" fill="#0f172a">
<text x="28" y="30">Synthetic paths: shared versus separately referenced return</text>
<text x="30" y="68">Shared model</text><text x="402" y="68">Separate model</text>
<text x="42" y="104">B+</text><text x="42" y="262">B−</text><text x="163" y="125">P</text><text x="163" y="214">S</text><text x="272" y="192">M</text>
<text x="412" y="104">B+</text><text x="412" y="262">B−</text><text x="534" y="125">P</text><text x="534" y="214">S</text><text x="648" y="192">M</text>
<text x="28" y="320">Named segments only; not wiring, geometry, or proof of EMC performance.</text></g>
<g fill="none" stroke-width="3" marker-end="url(#a)">
<path d="M64 102 L149 115 M185 122 L254 174 M64 107 L145 197 M184 202 L254 184 M270 200 L270 251 L69 251" stroke="#1d4ed8"/>
<path d="M435 102 L518 115 M555 122 L626 174 M643 200 L643 253 L439 253" stroke="#1d4ed8"/>
<path d="M435 111 L520 197 M530 225 L487 239 L438 244" stroke="#0f766e"/>
<path d="M47 239 L47 119 M417 239 L417 119" stroke="#334155"/>
</g></svg>
"""
    path.write_text(diagram, encoding="utf-8")


if __name__ == "__main__":
    for shared in (True, False):
        print("paper", shared, balances(cases(shared), ("B+", "B-", "P", "M", "S")),
              "increment mV", added_signal_drop_mV(shared, F(1), F(4), F(3), F(5), F(30)))
    render()
