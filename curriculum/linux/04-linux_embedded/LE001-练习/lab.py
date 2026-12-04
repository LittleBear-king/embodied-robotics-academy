from pathlib import Path
import errno, hashlib, json, os, shutil, stat, subprocess, tempfile
from inspect_elf import inspect

def run(args,cwd,check=True):
    return subprocess.run(args,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=check,env=dict(os.environ, LC_ALL='C'))
def check(ok,msg):
    if not ok: raise AssertionError(msg)
def main():
    with tempfile.TemporaryDirectory(prefix='le001_') as td:
        d=Path(td)
        src=d/'version.c'
        src.write_text('#include <stdio.h>\nint main(void){ puts("edgeota:lesson-fixture"); return 0; }\n')
        cc=shutil.which('cc'); re=shutil.which('readelf')
        check(cc and re,"requires Linux x86_64/aarch64 little-endian with native cc and readelf")
        check(os.uname().machine in ('x86_64','aarch64'),"unsupported host for this lab")
        run([cc,'-c','version.c','-o','unit.o'],d)
        run([cc,'version.c','-o','good'],d)
        missing=str(d/'no-such-runtime'/'ld-fixture.so')
        run([cc,'version.c','-Wl,--dynamic-linker='+missing,'-o','wrong-loader'],d)
        good=(d/'good').read_bytes(); rel=(d/'unit.o').read_bytes(); bad=(d/'wrong-loader').read_bytes()
        gh=inspect(good); rh=inspect(rel); bh=inspect(bad)
        check(rh[0]==1 and rh[2] is None,"object must be ET_REL")
        check(gh[0] in (2,3) and gh[1]==rh[1]==bh[1] and gh[2] and Path(gh[2]).is_file(),"native loader required")
        check(gh[1]=={'aarch64':183,'x86_64':62}[os.uname().machine],"wrong host compiler")
        check(bh[2]==missing and not Path(missing).exists(),"bad target must name missing loader")
        for name, expected in [('good',gh),('wrong-loader',bh),('unit.o',rh)]:
            txt=run([re,'-lW',name],d).stdout.decode()
            check((f'Requesting program interpreter: {expected[2]}]' in txt) if expected[2] else ('Requesting program interpreter:' not in txt),"second reader disagrees")
        check(run(['./good'],d).stdout==b'edgeota:lesson-fixture\n',"unexpected known source result")
        try: run(['./wrong-loader'],d)
        except FileNotFoundError as e: check(e.errno==errno.ENOENT,"unexpected errno")
        else: raise AssertionError("bad loader unexpectedly ran")
        check((d/'wrong-loader').is_file() and os.access(d/'wrong-loader',os.X_OK),"must still exist and be executable")
        (d/'good').chmod(0o600)
        try: run(['./good'],d)
        except PermissionError as e: check(e.errno==errno.EACCES,"expected EACCES")
        else: raise AssertionError("nonexecutable object ran")
        check(hashlib.sha256((d/'good').read_bytes()).digest()==hashlib.sha256(good).digest(),"mode must not alter content digest")
        for data,reason in [(b'no ELF','not-ELF'),(good[:10],'outside-file'),(good[:4]+bytes([1])+good[5:],'outside-ELF64-LE-v1')]:
            try: inspect(data)
            except ValueError as e: check(str(e)==reason,"unexpected parser verdict")
            else: raise AssertionError("must reject out-of-scope fixture")
        print('PASS 1: compiler object is relocatable; no program interpreter')
        print('PASS 2: native object, executable and bad-loader executable agree on machine')
        print('PASS 3: independent readelf agrees on all three interpreter observations')
        print('PASS 4: controlled native executable prints known version marker')
        print('PASS 5: existing executable with missing interpreter gives ENOENT')
        print('PASS 6: same content hash but removed execute permission gives EACCES')
        print('PASS 7: non-ELF, short header and unsupported ELF class rejected')
        print('NOT TESTED: target boot, target userland, ABI completeness, hardware')
if __name__=='__main__':main()
