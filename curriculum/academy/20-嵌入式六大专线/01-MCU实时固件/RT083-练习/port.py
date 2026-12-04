from itertools import product

class PaperFault(Exception):
    pass

class FakePort:
    def __init__(self, script):
        self.script=script
        self.calls=[]
    def _step(self, name, *args):
        self.calls.append((name,*args))
        v=self.script[name]
        if v=='fault':
            raise PaperFault(name)
        return v
    def acquire(self):
        return self._step('acquire')
    def peek(self):
        return self._step('peek')
    def mark(self,value):
        return self._step('mark',value)
    def release(self):
        return self._step('release')

def examine(port):
    try:
        got=port.acquire()
    except PaperFault:
        return 'acquire-error'
    if not got:
        return 'busy'
    try:
        try:
            val=port.peek()
        except PaperFault:
            result='peek-error'
        else:
            if val is None:
                result='empty'
            else:
                try:
                    port.mark(val)
                except PaperFault:
                    result='mark-error'
                else:
                    result='paper-marked'
    finally:
        try:
            port.release()
        except PaperFault:
            result='release-error'
    return result

def oracle(s):
    a,p,m,r=(s[k] for k in ('acquire','peek','mark','release'))
    prefix=(('acquire',),)
    if a is not True:
        return ('acquire-error' if a=='fault' else 'busy'),prefix
    cases={
        'fault':('peek-error',()),
        None:('empty',()),
        0:('mark-error' if m=='fault' else 'paper-marked',(('mark',0),)),
        7:('mark-error' if m=='fault' else 'paper-marked',(('mark',7),)),
    }
    label,mid=cases[p]
    return ('release-error' if r=='fault' else label),prefix+(('peek',),)+mid+(('release',),)

def check(values,want=None):
    scripted=dict(zip(('acquire','peek','mark','release'),values))
    fake=FakePort(scripted)
    got=examine(fake),tuple(fake.calls)
    expected=oracle(scripted)
    if got!=expected or (want is not None and got!=want):
        raise RuntimeError((values,got,expected,want))
    return got

def main():
    A=(('acquire',),)
    P=A+(('peek',),)
    R=(('release',),)
    cases=[
        ((False,7,True,True),('busy',A)),
        (('fault',7,True,True),('acquire-error',A)),
        ((True,'fault',True,True),('peek-error',P+R)),
        ((True,None,True,True),('empty',P+R)),
        ((True,0,True,True),('paper-marked',P+(('mark',0),)+R)),
        ((True,7,'fault',True),('mark-error',P+(('mark',7),)+R)),
        ((True,7,'fault','fault'),('release-error',P+(('mark',7),)+R)),
        ((True,None,True,'fault'),('release-error',P+R)),
    ]
    for i,(values,want) in enumerate(cases,1):
        print(i,check(values,want))
    count=0
    for values in product((False,True,'fault'),(None,0,7,'fault'),(True,'fault'),(True,'fault')):
        check(values)
        count+=1
    print('exhaustive',count,'paper trace only')
if __name__=='__main__':
    main()
