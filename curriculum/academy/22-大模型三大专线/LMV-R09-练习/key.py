import unicodedata as u
import sys

profiles = set(range(65,91))|set(range(97,123))|{0xE9,0xC5,0x301,0x30A,0x327,0xFF21}

def key(field, mode):
    x = [int(token,16) for token in field.split(',')]
    if any(ch not in profiles for ch in x):
        raise ValueError('profile')
    s = ''.join(map(chr,x))
    return s if mode=='raw' else u.normalize('NFKC' if mode=='compat' else 'NFC',s)

def run():
    mode = sys.argv[1] if len(sys.argv)>1 else 'good'
    for n,line in enumerate(open('pairs.txt',encoding='ascii'),1):
        ref,p,q = line.split()
        try:
            out = 'same' if key(p,mode)==key(q,mode) else 'distinct'
        except ValueError:
            out = 'invalid'
        if out != ref:
            raise RuntimeError(f'vector {n}')
        print(n,out)

    ids = set()
    owners = {}
    for n,line in enumerate(open('ledger.txt',encoding='ascii'),1):
        ref,asset,namespace,raw = line.split()
        try:
            record = namespace,key(raw,mode)
        except ValueError:
            out = 'invalid'
        else:
            if asset in ids:
                out = 'id_conflict'
            elif record in owners:
                out = 'collision'
            else:
                ids.add(asset)
                owners[record] = asset
                out = 'add'
        if out != ref:
            raise RuntimeError(f'vector ledger {n}')
        print('ledger',n,out)

if __name__ == '__main__':
    run()
