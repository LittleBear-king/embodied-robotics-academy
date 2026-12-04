"""Synthetic static offset aggregation; never asks a device for samples."""
from dataclasses import dataclass
from fractions import Fraction as F
@dataclass(frozen=True)
class Row:
    t:int
    temperature_band:str
    token:str
    code:int
    quality:str
def offset(rows, band, token, minimum=3, max_span=2):
    if minimum<2 or max_span<0 or not band or not token:
        raise ValueError('invalid contract')
    values=[]
    prev=None
    for row in rows:
        if prev is not None and row.t<=prev: raise ValueError('time order')
        prev=row.t
        if row.temperature_band==band and row.token==token and row.quality=='synthetic-zero-stable':
            values.append(row.code)
    if len(values)<minimum: return 'insufficient',None,len(values)
    if max(values)-min(values)>max_span: return 'unstable',None,len(values)
    return 'estimated',F(sum(values),len(values)),len(values)
if __name__=='__main__':
    rows=[Row(i,'A','repeat-1',x,'synthetic-zero-stable') for i,x in enumerate([99,100,100])]
    print(offset(rows,'A','repeat-1'))
