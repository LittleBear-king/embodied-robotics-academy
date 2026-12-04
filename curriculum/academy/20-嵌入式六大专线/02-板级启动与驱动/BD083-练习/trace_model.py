"""In-memory symbolic observer only: no hardware, command transport, or clock."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Mark:
    era: str
    role: str
    symbols: tuple
    begin: int
    end: int


class Recorder:
    def __init__(self):
        self._marks=[]

    def add(self,era,role,symbols,begin,end):
        data=tuple(symbols)
        if (not isinstance(era,str) or not era or role not in {'lead','body'}
                or any(x not in {'a','b'} for x in data)
                or any(type(t) is not int or t < 0 for t in (begin,end))
                or begin>=end):
            raise ValueError("bad fictional mark")
        self._marks.append(Mark(era,role,data,begin,end))

    def snapshot(self):
        return tuple(self._marks)


def verify(marks,era,deadline):
    if type(deadline) is not int or deadline<0:
        raise ValueError("bad fictional deadline")
    if len(marks)<2:
        return 'partial',('event-count',)
    if len(marks)>2:
        return 'mismatch',('event-count',)
    a,b=marks
    problems=[]
    if (a.role,b.role)!=('lead','body'):
        problems.append('sequence')
    if a.era!=era or b.era!=era:
        problems.append('scope')
    if (len(a.symbols),len(b.symbols))!=(2,3):
        problems.append('segment-length')
    if not 1<=b.begin-a.end<=3:
        problems.append('gap')
    if max(a.end,b.end)>deadline:
        problems.append('deadline')
    return ('mismatch' if problems else 'matches',tuple(problems))
