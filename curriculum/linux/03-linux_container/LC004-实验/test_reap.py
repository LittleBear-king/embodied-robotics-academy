import signal
import unittest
from reap import decode, sample, gated

class Tests(unittest.TestCase):
    def test_success(self): self.assertEqual(sample(0),(True,'exit',0))
    def test_failure(self): self.assertEqual(sample(17),(True,'exit',17))
    def test_signal_status_only(self): self.assertEqual(decode(signal.SIGTERM),('signal',signal.SIGTERM))
    def test_gate(self): self.assertEqual(gated(),((0,0),0,'already-collected'))

if __name__=='__main__': unittest.main()
