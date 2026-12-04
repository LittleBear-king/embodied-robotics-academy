import unittest
from lab import run

class TestTimeline(unittest.TestCase):
    def test_first_event_is_not_text(self):
        r=run("base")
        self.assertEqual((r["client_first_event"],r["client_text_ready"],r["client_mock_frame"]),(12,55,64))
    def test_queue_moves_server(self):
        self.assertEqual(run("queue")["server_first_sample"]-run("base")["server_first_sample"],80)
    def test_buffer_does_not_move_server(self):
        self.assertEqual(run("buffer")["server_first_sample"],run("base")["server_first_sample"])
        self.assertEqual(run("buffer")["client_mock_frame"],144)
    def test_split_no_replacement(self):
        r=run("split")
        self.assertEqual((r["client_text_ready"],r["client_mock_frame"],r["result"]),(70,80,"鸭"))
    def test_missing_not_zero(self):
        self.assertIsNone(run("empty")["client_mock_frame"])
if __name__ == "__main__":
    unittest.main()
