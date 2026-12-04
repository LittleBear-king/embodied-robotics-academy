"""Read fixed synthetic fragments; never evaluate or run command-line text."""
import json
from pathlib import Path
import re

TOKEN = re.compile(r'[a-z_][a-z_0-9]*(?:=[a-z_0-9-]*)?|--')


def load_cases():
    return json.loads(Path(__file__).with_name('cases.json').read_text(encoding='utf-8'))


def split_fragment(text):
    if not isinstance(text, str) or not re.fullmatch(r'[a-z_0-9= \t-]*', text):
        raise ValueError('unsupported classroom characters')
    tokens = tuple(text.split())
    if any(not TOKEN.fullmatch(token) for token in tokens):
        raise ValueError('unsupported classroom token')
    return tokens


def derive(fragments):
    tokens, replaced, fragment_names = [], [], set()
    for fragment in fragments:
        name = fragment['source']
        if name in fragment_names or fragment['action'] not in ('append', 'replace'):
            raise ValueError('duplicate fragment source or unsupported assembly action')
        fragment_names.add(name)
        current = split_fragment(fragment['body'])
        if fragment['action'] == 'replace':
            replaced.extend(dict.fromkeys(source for _, source in tokens))
            tokens.clear()
        tokens.extend((token, name) for token in current)

    separator = next((i for i, (token, _) in enumerate(tokens) if token == '--'), None)
    before = tokens if separator is None else tokens[:separator]
    passed = () if separator is None else tuple(token for token, _ in tokens[separator + 1:])
    scalar, accumulated, invalid, unknown = None, [], [], []
    for i, (token, source) in enumerate(before):
        key, sep, value = token.partition('=')
        if key not in ('lesson_mode', 'lesson_hook'):
            unknown.append(token)
        elif not sep or not value:
            invalid.append(token)
        elif key == 'lesson_mode':
            scalar = (value, source, i)
        else:
            accumulated.append(value)
    return dict(tokens=tuple(tokens), separator=separator, passed=passed,
                scalar=scalar, accumulated=tuple(accumulated),
                unknown=tuple(unknown), invalid=tuple(invalid),
                replaced_sources=tuple(replaced))


if __name__ == '__main__':
    for name, sample in load_cases().items():
        print(name, json.dumps(derive(sample), sort_keys=True))
