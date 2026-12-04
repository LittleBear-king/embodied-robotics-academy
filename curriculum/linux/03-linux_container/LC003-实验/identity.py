"""只模拟普通非特权凭据的 DAC 模式位；不执行任何真实权限修改。"""
from dataclasses import dataclass
@dataclass(frozen=True)
class Subject:
    uid: int
    gid: int
    supplementary: frozenset = frozenset()
@dataclass(frozen=True)
class Node:
    uid: int
    gid: int
    mode: int
def translate(uid, spans):
    """单层映射，容器起点、外部起点、长度。输入表须无重叠。"""
    if uid < 0: raise ValueError('negative id')
    for i,(inner,outer,n) in enumerate(spans):
        if min(inner,outer)<0 or n<=0: raise ValueError('invalid span')
        for a,b,k in spans[:i]:
            if (inner<a+k and a<inner+n) or (outer<b+k and b<outer+n):
                raise ValueError('overlap')
    for inner,outer,n in spans:
        if inner<=uid<inner+n: return outer+uid-inner
    return None
def decide(s,node,want):
    if not 0<want<8 or not 0<=node.mode<=0o777: raise ValueError('mask')
    if s.uid==0: raise ValueError('特权情况超出模型')
    if s.uid==node.uid: cls,shift='owner',6
    elif s.gid==node.gid or node.gid in s.supplementary: cls,shift='group',3
    else: cls,shift='other',0
    have=(node.mode>>shift)&7
    return cls,have,(have&want)==want
def check_path(subject, directories, leaf, want):
    for i,node in enumerate(directories):
        cls,_,ok=decide(subject,node,1)
        if not ok: return 'directory:'+str(i),cls,False
    cls,_,ok=decide(subject,leaf,want)
    return 'leaf',cls,ok
