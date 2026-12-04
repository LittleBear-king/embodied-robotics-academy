"""纯符号的 PID 树和视图对照，不枚举本机进程。"""
class Diagram:
    def __init__(self):
        self.parent={'root':None}
        self.tasks={}
        self.numbers={}
    def add_scope(self, name, parent):
        if name in self.parent or parent not in self.parent:
            raise ValueError('invalid scope edge')
        self.parent[name]=parent
    def chain(self,scope):
        result=[]
        while scope is not None:
            result.append(scope)
            scope=self.parent[scope]
        return result
    def add(self, label, scope, ids):
        chain=self.chain(scope)
        if label in self.tasks or set(chain)!=set(ids) or any(pid<=0 for pid in ids.values()):
            raise ValueError('invalid task')
        if any(k in self.numbers for k in ids.items()):
            raise ValueError('PID collision in the same scope')
        self.tasks[label]=dict(ids)
        self.numbers.update((k,label) for k in ids.items())
    def pid(self, scope, task):
        self.chain(scope)
        return self.tasks[task].get(scope)
    def lookup(self, scope, pid):
        self.chain(scope)
        return self.numbers.get((scope,pid))
    def listing(self, procfs_scope):
        self.chain(procfs_scope)
        return {pid:label for (scope,pid),label in self.numbers.items() if scope==procfs_scope}
    def vector(self, procfs_scope, task, native_scope):
        """教学映射向量（不是 Linux status 文件解析器）。"""
        ids=self.tasks[task]
        outer=self.chain(native_scope)[::-1]
        if set(ids)!=set(outer) or procfs_scope not in outer:
            raise ValueError('incomparable view')
        return tuple(ids[s] for s in outer[outer.index(procfs_scope):])
