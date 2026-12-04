"""教学监督器状态机；没有进程创建、信号或系统管理接口。"""
from dataclasses import dataclass
@dataclass
class Worker:
    parent:str
    state:str='running'
    exit_reason:str|None=None

class Scope:
    def __init__(self):
        self.open=True
        self.workers={}
    def spawn(self,key,parent='init'):
        if not self.open or key in self.workers or key=='init':
            raise ValueError('invalid spawn')
        if parent!='init' and self.workers[parent].state!='running':
            raise ValueError('inactive parent')
        self.workers[key]=Worker(parent)
    def finish(self,key,why):
        w=self.workers[key]
        if w.state!='running':raise ValueError('already finished')
        w.state='pending'
        w.exit_reason=why
        for child in self.workers.values():
            if child.parent==key and child.state!='collected':
                child.parent='init'
    def reap(self,parent,key):
        w=self.workers[key]
        if parent!=w.parent or w.state!='pending':
            raise ValueError('no matching event')
        w.state='collected'
        return w.exit_reason
    def init_lost(self):
        self.open=False
        for w in self.workers.values():
            if w.state=='running':
                w.state='scope-stopped'
