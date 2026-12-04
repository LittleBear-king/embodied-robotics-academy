"""离线教学夹具。只计算内存中字节的摘要，不读取真实设备。"""
import hashlib
import json
import unittest

def digest(data):
    return hashlib.sha256(data).hexdigest()

def compare(a, b, field):
    left, right = a.get(field), b.get(field)
    if left is None or right is None:
        return '未知'
    return '一致' if left == right else '不同'

def manifest(source, config, artifact):
    return dict(release='6.6.0-duck', source=digest(source),
                config=digest(config), artifact=digest(artifact))

A = manifest(b'demo:base', b'CONFIG_DEMO=y\n', b'mock image A')
B = manifest(b'demo:vendor patch', b'CONFIG_DEMO=y\n', b'mock image B')
C = manifest(b'demo:base', b'CONFIG_DEMO=y\n', b'mock image C')
D = manifest(b'demo:base', b'# CONFIG_DEMO is not set\n', b'mock image D')

class Cases(unittest.TestCase):
    def test_name(self): self.assertEqual(compare(A, B, 'release'), '一致')
    def test_source(self): self.assertEqual(compare(A, B, 'source'), '不同')
    def test_inputs(self): self.assertEqual(compare(A, C, 'config'), '一致')
    def test_outputs(self): self.assertEqual(compare(A, C, 'artifact'), '不同')
    def test_missing(self): self.assertEqual(compare({}, {}, 'source'), '未知')
    def test_config(self): self.assertEqual(compare(A, D, 'config'), '不同')
    def test_copy(self): self.assertEqual(compare(A, dict(A), 'artifact'), '一致')

if __name__ == '__main__':
    for label, row in [('A', A), ('B', B), ('C', C), ('D', D), ('E', {'release': A['release']})]:
        print(label, json.dumps({key: compare(A, row, key) for key in A}, ensure_ascii=False))
    unittest.main()
