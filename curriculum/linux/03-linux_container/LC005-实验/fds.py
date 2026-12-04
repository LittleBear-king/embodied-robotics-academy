"""观察仅本实验拥有的临时文件与管道。"""
import os
import subprocess
import sys
import tempfile

CODE = """
import os,sys
fd=int(sys.argv[1]); expected=tuple(map(int,sys.argv[2:]))
try:
    stat=os.fstat(fd)
except OSError:
    print('absent')
else:
    print('match' if (stat.st_dev,stat.st_ino)==expected else 'different')
"""
def inherit(pass_fd):
    with tempfile.TemporaryFile() as file:
        fd=file.fileno()
        st=os.fstat(fd)
        argv=[sys.executable,'-B','-c',CODE,str(fd),str(st.st_dev),str(st.st_ino)]
        return subprocess.check_output(argv, text=True, timeout=5,
                                       pass_fds=(fd,) if pass_fd else ()).strip()

def shared_offset():
    with tempfile.TemporaryFile() as file:
        file.write(b'ABCDE')
        file.flush()
        file.seek(0)
        fd=file.fileno()
        code='import os,sys;os.write(1,os.read(int(sys.argv[1]),2))'
        first=subprocess.check_output([sys.executable,'-B','-c',code,str(fd)],
                                      pass_fds=(fd,),timeout=5)
        return first,os.read(fd,2)
def eof():
    r,w=os.pipe()
    other=None
    try:
        other=os.dup(w)
        os.close(w)
        w=None
        os.set_blocking(r,False)
        try: os.read(r,1)
        except BlockingIOError: before='pending'
        else: raise AssertionError('still has writer')
        os.write(other,b'A')
        os.close(other)
        other=None
        return before,os.read(r,1),os.read(r,1)
    finally:
        for fd in (r,w,other):
            if fd is not None: os.close(fd)
