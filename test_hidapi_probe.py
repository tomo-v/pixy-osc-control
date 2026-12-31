import unittest
from unittest.mock import Mock, patch

from hidapi_probe import run, snapshot


class ProbeTests(unittest.TestCase):
    def test_read_only(self):
        device = Mock()
        device.write.return_value = 32
        device.read.side_effect = [
            [0] * 32,  # unrelated report
            list(bytes.fromhex("090101010001000103")) + [0] * 23,
            list(bytes.fromhex("09040201000200020201")) + [0] * 22,
        ]
        self.assertEqual(snapshot(device), {"mode": 3, "gesture": 1})
        self.assertEqual([c.args[0] for c in device.write.call_args_list], [
            bytes.fromhex("09010101") + bytes(28),
            bytes.fromhex("090402010001000102") + bytes(23),
        ])

    @patch("hidapi_probe.set_tracking")
    @patch("hidapi_probe.snapshot")
    def test_skip_inactive_modes(self, read, write):
        for mode in (2, 3):
            read.return_value = {"mode": mode, "gesture": 1}
            with self.assertRaises(RuntimeError):
                run(Mock(), None, True)
        write.assert_not_called()

    @patch("hidapi_probe.set_tracking")
    @patch("hidapi_probe.snapshot")
    def test_restore_after_failed_readback(self, read, write):
        for mode in (0, 1):
            initial = {"mode": mode, "gesture": 0}
            read.side_effect = [initial, TimeoutError(), initial]
            write.reset_mock()
            with self.assertRaises(TimeoutError):
                run(Mock(), None, True)
            self.assertEqual([c.args[1] for c in write.call_args_list], [1-mode, mode])
