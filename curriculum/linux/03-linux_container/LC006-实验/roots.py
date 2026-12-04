"""仅用虚构目录表说明逻辑根、工作目录与包根。不是路径授权工具。"""
from dataclasses import dataclass

def components(value):
    if not isinstance(value,str) or not value or '\x00' in value:
        raise ValueError('invalid input')
    if any(part in ('..','.') for part in value.split('/')):
        raise ValueError('模型不解释点分量')
    if '//' in value:
        raise ValueError('模型不解释重复分隔符')
    return tuple(part for part in value.split('/') if part)

@dataclass(frozen=True)
class Process:
    root: tuple
    cwd: tuple

def resolve(proc, query, tree, directory=None):
    parts=components(query)
    if query.startswith('/'):
        base, why=proc.root,'process-root'
    elif directory is not None:
        base, why=directory,'given-directory'
    else:
        base, why=proc.cwd,'working-directory'
    candidate=base+parts
    if query.endswith('/') and candidate in tree:
        raise NotADirectoryError(query)
    return why,candidate,tree[candidate]

def resolve_asset(package, name, tree):
    if name.startswith('/') or name.endswith('/'):
        raise ValueError('清单只接受相对文件名')
    candidate=package+components(name)
    return candidate,tree[candidate]
