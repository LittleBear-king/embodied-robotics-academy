"""仅等待本例创建的无副作用子进程。"""
import os
import subprocess
import sys

def decode(status):
    if os.WIFEXITED(status):
        return 'exit', os.WEXITSTATUS(status)
    if os.WIFSIGNALED(status):
        return 'signal', os.WTERMSIG(status)
    raise ValueError('本例只解码终止事件')

def sample(code):
    child = subprocess.Popen([sys.executable, '-B', '-c',
                              'import sys;sys.exit(int(sys.argv[1]))', str(code)])
    try:
        pid, status = os.waitpid(child.pid, 0)
        reason, value = decode(status)
        child.returncode = value if reason == 'exit' else -value
        return pid == child.pid, reason, value
    finally:
        child.wait()

def gated():
    read_fd, write_fd = os.pipe()
    try:
        child = subprocess.Popen([sys.executable, '-B', '-c',
                                  'import os,sys;sys.exit(0 if os.read(int(sys.argv[1]),1)==b"x" else 1)',
                                  str(read_fd)], pass_fds=(read_fd,))
        try:
            before = os.waitpid(child.pid, os.WNOHANG)
            os.write(write_fd, b'x')
            after = child.wait(timeout=8)
            try:
                os.waitpid(child.pid, os.WNOHANG)
            except ChildProcessError:
                return before, after, 'already-collected'
            raise AssertionError('重复等待不应返回子进程状态')
        finally:
            os.close(write_fd)
            write_fd = None
            child.wait(timeout=8)
    finally:
        os.close(read_fd)
        if write_fd is not None:
            os.close(write_fd)
