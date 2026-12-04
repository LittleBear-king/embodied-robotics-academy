import json
from pathlib import Path


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def decode(domains, ref, stream, start):
    if not isinstance(ref, str) or ref not in domains:
        raise ValueError('missing-parent')
    domain = domains[ref]
    if domain.get('kind') == 'nexus':
        raise ValueError('nexus-out-of-scope')
    width = domain['width']
    cells = stream[start:start + width]
    if len(cells) != width:
        raise ValueError('short-specifier')
    if any(type(c) is not int or not 0 <= c < 2**32 for c in cells):
        raise ValueError('invalid-cell')
    local = cells[0]
    if local >= domain['limit']:
        raise ValueError('local-out-of-range')
    sense = 'not-encoded' if width == 1 else domain['flags'].get(str(cells[1]))
    if sense is None:
        raise ValueError('unknown-trigger')
    return [ref, local, sense], start + width


def audit(packet, name):
    row = packet['consumers'][name]
    out = dict(declared=[], errors=[], notes=[], missing=[], observed={})
    extended = 'extended' in row
    if extended and 'interrupts' in row:
        out['notes'].append('legacy-shadowed')
    stream = row['extended'] if extended else row['interrupts']
    start = 0
    decoded = []
    try:
        if not stream:
            raise ValueError('empty-specifier')
        while start < len(stream):
            if extended:
                ref, start = stream[start], start + 1
            else:
                ref = row.get('parent', row.get('tree_parent'))
            item, start = decode(packet['domains'], ref, stream, start)
            decoded.append(item)
    except ValueError as e:
        out['errors'].append(str(e))
        return out
    out['declared'] = decoded
    for index, (ref, local, _) in enumerate(decoded):
        matches = [o for o in packet['observations']
                   if (o['snapshot'], o['round'], o['consumer'], o['index'],
                       o['domain'], o['local']) ==
                      (packet['snapshot'], packet['round'], name, index, ref, local)]
        if len(decoded) == 1:
            if len(matches) == 1:
                observation = matches[0]
                out['observed'] = {'linux_irq': observation['linux_irq']}
                out['missing'] = [k for k in ('handler', 'delivery')
                                  if observation.get(k) is not True]
            else:
                out['missing'] = ['provider-map', 'handler', 'delivery']
                if matches:
                    out['notes'].append('observation-ambiguous')
        else:
            for k in ('provider-map', 'handler', 'delivery'):
                if len(matches) != 1 or (k != 'provider-map' and matches[0].get(k) is not True):
                    out['missing'].append(f'{index}:{k}')
    return out


if __name__ == '__main__':
    dataset = load(Path(__file__).with_name('sample.json'))
    for name in dataset['consumers']:
        print(name, json.dumps(audit(dataset, name), sort_keys=True))
