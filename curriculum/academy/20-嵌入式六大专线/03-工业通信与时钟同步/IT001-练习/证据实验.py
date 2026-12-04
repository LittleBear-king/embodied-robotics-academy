"""Synthetic protocol only. No I/O beyond stdout; run with Python 3."""
import binascii
import struct
import unittest
from collections import defaultdict

def cmd(session=17, seq=29, op=1, angle=-125):
    return struct.pack('>HHBh', session, seq, op, angle)

def uart(p):
    frame = bytes([len(p)]) + p
    return b'\xa5' + frame + struct.pack('>H', binascii.crc_hqx(frame, 0xffff))

def decode_uart(chunks):
    # Offline capture begins at a known frame boundary; stop rather than guessing on corruption.
    data = b''.join(chunks)
    out = []
    while data:
        if len(data) < 4 or data[:1] != b'\xa5' or data[1] != 7:
            raise ValueError('bad header/length')
        n = data[1] + 4
        if len(data) < n or uart(data[2:n-2]) != data[:n]:
            raise ValueError('truncated/CRC')
        out.append(data[2:n-2])
        data = data[n:]
    return out

def can_frames(p):
    # Fictional ID 0x321, single sender. Session + sequence repeated on every fragment.
    return [(0x321, p[:4]+bytes([i])+part) for i, part in enumerate((p[4:5], p[5:]))]

def decode_can(frames):
    groups = defaultdict(dict)
    for arb, d in frames:
        if arb != 0x321: continue
        if len(d) not in (6,7) or d[4] not in (0,1) or len(d) != 6+d[4]:
            raise ValueError('shape')
        group = groups[d[:4]]
        if d[4] in group and group[d[4]] != d[5:]:
            raise ValueError('contradictory repeat')
        group[d[4]] = d[5:]
    return {key: (key + group[0] + group[1] if len(group)==2 else None)
            for key, group in groups.items()}

def verdict(p, events):
    # Observations supplied by a fixture, never manufactured from a decoding result.
    key = struct.unpack('>HHBh', p)
    seen = {kind for kind, payload in events if payload == key}
    return tuple(k in seen for k in ('local_copy','remote_decode','accepted','pose_in_band'))

class Evidence(unittest.TestCase):
    def test_golden_vectors(self):
        p = cmd()
        self.assertEqual(p.hex(),'0011001d01ff83')
        self.assertEqual(uart(p).hex(),'a5070011001d01ff831e07')
        self.assertEqual([x.hex() for _,x in can_frames(p)],['0011001d0001','0011001d01ff83'])
        crc = 0xffff
        for value in bytes.fromhex('070011001d01ff83'):
            crc ^= value << 8
            for _ in range(8):
                crc = ((crc << 1) ^ (0x1021 if crc & 0x8000 else 0)) & 0xffff
        self.assertEqual(crc,0x1e07)
    def test_multiple_reads_and_records(self):
        p=cmd(); wire=uart(p)+uart(cmd(seq=30))
        for n in range(1,len(wire)+1):
            self.assertEqual(decode_uart([wire[i:i+n] for i in range(0,len(wire),n)]),[p,cmd(seq=30)])
    def test_integrity(self):
        w=bytearray(uart(cmd())); w[6]^=1
        for bad in [w,uart(cmd())[:-1],b'\x00'+uart(cmd())[1:]]:
            with self.assertRaises(ValueError): decode_uart([bad])
    def test_cross_carrier(self):
        p=cmd(); a,b=can_frames(p)
        self.assertEqual(decode_can([b,a,a])[p[:4]],decode_uart([uart(p)])[0])
    def test_missing_and_conflict(self):
        p=cmd(); a,b=can_frames(p)
        self.assertIsNone(decode_can([a])[p[:4]])
        with self.assertRaises(ValueError): decode_can([b,(b[0],b[1][:-1]+b'\x42')])
    def test_session_isolation(self):
        p,q=cmd(),cmd(session=18)
        self.assertEqual(list(decode_can([can_frames(p)[0],can_frames(q)[1]]).values()),[None,None])
    def test_evidence_not_implied(self):
        p=cmd(); key=struct.unpack('>HHBh',p)
        self.assertEqual(verdict(p,[('local_copy',key),('accepted',(18,)+key[1:])]),(True,False,False,False))
        self.assertEqual(verdict(p,[('accepted',key)]),(False,False,True,False))
        self.assertEqual(verdict(p,[('pose_in_band',key)]),(False,False,False,True))
if __name__=='__main__': unittest.main(verbosity=2)
