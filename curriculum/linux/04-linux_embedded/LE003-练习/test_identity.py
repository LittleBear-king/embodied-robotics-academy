from identity import summarize
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
class Identity(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.d=Path(self.tmp.name)
        (self.d/"model").write_bytes(b"Duck control fixture\0")
        (self.d/"compatible").write_bytes(b"example,duck-rev-b\0example,soc17\0")
        (self.d/"os-release").write_text('ID=ducklab\nVERSION_ID="2.4"\n')
    def test_order(self): self.assertEqual(summarize(self.d)["兼容顺序"],["example,duck-rev-b","example,soc17"])
    def test_version(self): self.assertEqual(summarize(self.d)["版本标记"],"2.4")
    def test_no_hardware_claim(self): self.assertIsNone(summarize(self.d)["实物板号"])
    def test_no_kernel_claim(self): self.assertIsNone(summarize(self.d)["运行中内核"])
    def test_truncated(self):
        (self.d/"compatible").write_bytes(b"example,soc17")
        with self.assertRaises(ValueError): summarize(self.d)
    def test_missing(self):
        (self.d/"compatible").unlink()
        self.assertIsNone(summarize(self.d)["兼容顺序"])
if __name__=="__main__": unittest.main()
