import json
from pathlib import Path


def load():
    return json.loads(Path(__file__).with_name('graph.json').read_text(encoding='utf-8'))


def analyze(data, target):
    if target not in data['nodes']:
        raise ValueError('unknown-target')
    path, finished, cycles, rows = [], set(), [], []

    def visit(node):
        if node in path:
            cycles.append(path[path.index(node):] + [node])
            return
        if node in finished:
            return
        path.append(node)
        for edge in data['edges']:
            if edge[0] != node:
                continue
            provider = edge[3]
            if provider not in data['nodes']:
                state = 'undeclared-provider'
            else:
                key = [data['revision'], data['round'], *edge]
                evidence = [obs[-1] for obs in data['observations'] if obs[:-1] == key]
                state = evidence[0] if len(evidence) == 1 else (
                    'ambiguous' if evidence else 'unobserved')
            rows.append([*edge, state])
            if provider in data['nodes']:
                visit(provider)
        path.pop()
        finished.add(node)

    visit(target)
    return {'edges': rows, 'cycles': cycles,
            'all_edges_observed_ready': bool(rows) and not cycles and
            all(row[-1] == 'ready' for row in rows)}


if __name__ == '__main__':
    sample = load()
    for name in ('sampler', 'gallery', 'panel', 'rail'):
        print(name, json.dumps(analyze(sample, name)))
