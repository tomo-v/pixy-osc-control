import unittest
from unittest.mock import Mock

from pythonosc.osc_message_builder import OscMessageBuilder
from pixy import Pixy, report, CONTROLS, HID, V4L
import server


class Tests(unittest.TestCase):
    def test_reports(self):
        self.assertEqual(report("010100", b"\x01"),
                         bytes.fromhex("09 01 01 00 00 01 00 01 01") + bytes(23))

    def test_limits(self):
        for k, (low, high, _) in CONTROLS.items():
            self.assertIn(k, set(V4L) | set(HID) | {"tracking", "privacy"})
            for v in (low, high):
                self.assertEqual(server.validate("/pixy/" + k, [v]), (k, v))
            for v in (low - 1, high + 1, float("nan"), "1", True):
                with self.assertRaises(ValueError):
                    server.validate("/pixy/" + k, [v])

    def test_osc(self):
        camera = Mock()
        camera.change.return_value = {"pan": -10}
        for raw in (b"broken", b"/pixy/pan\0\0\0,i\0\0\0\0\0\xff"):
            server.receive(camera, raw, "test")
        camera.change.assert_not_called()
        msg = OscMessageBuilder(address="/pixy/pan")
        msg.add_arg(-10.1)
        server.receive(camera, msg.build().dgram, "test")
        camera.change.assert_called_once_with("pan", -10)

    def test_privacy(self):
        camera = Pixy.__new__(Pixy)
        camera.vendor = Mock(return_value=2)
        with self.assertRaises(ValueError):
            camera.change("tracking", 1)
        camera.vendor.assert_called_once_with("mode")

    def test_udp(self):
        camera = Mock()
        camera.change.return_value = {"zoom": 107}
        with server.OSCServer(("127.0.0.1", 0), server.Receiver) as udp:
            udp.camera = camera
            udp.timeout = 1
            client = server.SimpleUDPClient(*udp.server_address)
            client.send_message("/pixy/zoom", 107)
            udp.handle_request()
            client.close()
        camera.change.assert_called_once_with("zoom", 107)
