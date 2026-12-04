"""离线视图模型：路径查找与写时复制；非内核实现，不访问宿主文件。"""
from dataclasses import dataclass, field
from pathlib import PurePosixPath as P
@dataclass
class Layer:
    files: dict = field(default_factory=dict)
    hidden: set = field(default_factory=set)

def path(s):
    p = P(s)
    if not p.is_absolute() or '..' in p.parts or s.startswith('//'):
        raise ValueError('仅接受规范绝对路径')
    return p

class View:
    def __init__(self, image, mounts=None):
        self.image = image
        self.upper = Layer()
        self.mounts = {path(k):v for k,v in (mounts or {}).items()}

    def resolve(self, name):
        p = path(name)
        for mount in sorted(self.mounts, key=lambda m:-len(m.parts)):
            if p == mount or mount in p.parents:
                rel = str(p.relative_to(mount))
                return 'mount:'+str(mount), self.mounts[mount][rel]
        key = str(p)
        if key in self.upper.hidden:
            raise KeyError(key)
        if key in self.upper.files:
            return 'upper', self.upper.files[key]
        return 'image', self.image[key]

    def put(self, name, value):
        p = path(name)
        if any(m == p or m in p.parents for m in self.mounts):
            raise PermissionError('教学挂载均为只读')
        self.upper.hidden.discard(str(p))
        self.upper.files[str(p)] = value

    def remove(self, name):
        self.resolve(name)
        self.put(name, '')
        del self.upper.files[str(path(name))]
        self.upper.hidden.add(str(path(name)))
