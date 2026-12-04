import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zlib

BASE = Path(__file__).resolve().parent


def parse_link(blob, order):
    stop = blob.index(0)
    start = (stop + 4) & ~3
    if not stop or len(blob) != start + 4 or any(blob[stop:start]):
        raise ValueError('bad-debuglink-shape')
    return blob[:stop].decode('ascii'), int.from_bytes(blob[start:], order)


def match(blob, order, name, data):
    expected_name, expected_crc = parse_link(blob, order)
    if name != expected_name:
        return 'name-mismatch'
    if zlib.crc32(data) != expected_crc:
        return 'crc-mismatch'
    return 'debuglink-match-only'


def manifest(config, **files):
    return {'config': json.loads(config), 'config_sha256': hashlib.sha256(config).hexdigest(),
            'files': {name: hashlib.sha256(content).hexdigest()
                      for name, content in files.items()}}


def verify(reference, config, **files):
    return 'manifest-match-only' if reference == manifest(config, **files) else 'manifest-mismatch'


def run(*args, cwd):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True,
                          text=True, timeout=20,
                          env={'PATH':'/usr/bin:/bin', 'LC_ALL':'C'}).stdout


def native(config):
    names = ('cc', 'objcopy', 'readelf')
    paths = [shutil.which(name, path='/usr/bin:/bin') for name in names]
    if not all(paths):
        print('native: SKIPPED', dict(zip(names, map(bool, paths))))
        return
    cc, oc, reade = paths
    mark = json.loads(config)['mark']
    if type(mark) is not int or not 0 <= mark < 255:
        raise ValueError('mark-outside-model')
    with tempfile.TemporaryDirectory(prefix='lk005-') as folder:
        w = Path(folder)
        call = lambda *args: run(*args, cwd=w)
        source = (BASE / 'sample.c').read_bytes()
        (w / 'sample.c').write_bytes(source)
        for idx, value in (('a', mark), ('b', mark + 1)):
            (w / idx).mkdir()
            run(cc, '-g', '-c', '-x', 'c', '-DPAPER_MARK='+str(value),
                '../sample.c', '-o', 'full.o', cwd=w / idx)
            run(oc, '--only-keep-debug', 'full.o', 'paper.debug', cwd=w / idx)
        call(oc, '--strip-debug', 'a/full.o', 'a/main.o')
        call(oc, '--add-gnu-debuglink=a/paper.debug', 'a/main.o')
        call(oc, '--dump-section', '.gnu_debuglink=link.dat', 'a/main.o', 'probe.o')
        for item in ('full', 'main'):
            call(oc, '--dump-section', '.paper='+item+'.dat',
                 'a/'+item+'.o', item+'-probe.o')
        data = lambda name: (w / name).read_bytes()
        link, main = data('link.dat'), data('a/main.o')
        debug, swap = data('a/paper.debug'), data('b/paper.debug')
        order = {1:'little', 2:'big'}[main[5]]
        sections = {n: bool(re.search(r'\s\.debug_info\s', call(reade,'-SW','a/'+n)))
                    for n in ('full.o','main.o','paper.debug')}
        assert sections == {'full.o':True,'main.o':False,'paper.debug':True}
        assert data('full.dat') == data('main.dat') == bytes((76, mark))
        assert match(link, order, 'paper.debug', debug) == 'debuglink-match-only'
        # A debug file may not track constant bytes, so guarantee an independent
        # byte-level negative even if the two compiler debug products coincide.
        assert match(link, order, 'paper.debug', debug + b'X') == 'crc-mismatch'
        ticket = manifest(config, source=source, full=data('a/full.o'), main=main, debug=debug)
        assert verify(ticket, config, source=source, full=data('a/full.o'),
                      main=main, debug=debug + b'X') == 'manifest-mismatch'
        print('tools', [call(p, '--version').splitlines()[0] for p in paths])
        print('debug-info', sections, 'data-unchanged', data('main.dat').hex())
        print('positive', match(link, order, 'paper.debug', debug))
        print('same-name-modified-negative', match(link, order, 'paper.debug', debug+b'X'))
        print('other-fixture-same-name', match(link, order, 'paper.debug', swap))
        print('manifest', json.dumps(ticket, sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-only', action='store_true')
    if parser.parse_args().model_only:
        print('native: SKIPPED (--model-only); run unittest for local model evidence')
    else:
        native((BASE / 'config.json').read_bytes())
