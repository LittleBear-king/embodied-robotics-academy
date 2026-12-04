"""模拟名称作用域；不调用主机名改写、真实解析或命名空间接口。"""
from dataclasses import dataclass,replace
@dataclass(frozen=True)
class Names:
    hostname:str
    nis_domain:str
@dataclass(frozen=True)
class Workload:
    uts:str
    endpoint:str
    env_label:str
class Lab:
    def __init__(self):
        self.groups={}
    def seed(self,scope,hostname,domain):
        if scope in self.groups: raise ValueError('existing scope')
        self.groups[scope]=Names(hostname,domain)
    def copy_scope(self,old,new):
        if new in self.groups: raise ValueError('existing scope')
        self.groups[new]=replace(self.groups[old])
    def rename(self,scope,value):
        if not value: raise ValueError('empty name')
        self.groups[scope]=replace(self.groups[scope],hostname=value)
    def set_domain(self,scope,value):
        self.groups[scope]=replace(self.groups[scope],nis_domain=value)
    def observe(self,w):
        n=self.groups[w.uts]
        return {'hostname':n.hostname,'nis_domain':n.nis_domain,
                'scope':w.uts,'endpoint':w.endpoint,'app_label':w.env_label}
