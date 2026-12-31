"""Browser -> local HTTP -> OSC/UDP -> same receiver used by Max."""
import argparse
import json
import logging
import socketserver
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from pythonosc.osc_packet import OscPacket
from pythonosc.udp_client import SimpleUDPClient

from pixy import CONTROLS, V4L, Pixy, mode_state

events = deque(maxlen=80)
state = {}
lock = threading.Lock()


def log(line):
    logging.info("%s", line)
    with lock:
        events.appendleft(time.strftime("%H:%M:%S ") + line)


def validate(address, args):
    key = address.removeprefix("/pixy/")
    if address != "/pixy/" + key or key not in CONTROLS or len(args) != 1:
        raise ValueError("Expected /pixy/<control> and one number")
    v = args[0]
    low, high, _ = CONTROLS[key]
    if type(v) not in (int, float) or not low <= v <= high or (high - low <= 2 and v != int(v)):
        raise ValueError(f"{key}: expected {low}..{high} (integer for switches and modes)")
    return key, round(v)


def receive(camera, packet, source):
    try:
        messages = OscPacket(packet).messages
    except Exception as exc:
        log(f"ERROR {source} invalid OSC: {exc}")
        return
    for item in messages:
        msg = item.message
        label = f"{msg.address[:80]} {repr(msg.params)[:100]}"
        log(f"RX {source} {label}")
        try:
            key, value = validate(msg.address, msg.params)
            result = camera.change(key, value) if camera else {key: value}
            with lock:
                state.update(result)
            status = "SIM" if not camera else "READ" if result[key] == value else "CHECK"
            log(f"{status} {label} → {result}")
        except Exception as exc:
            log(f"ERROR {label} {exc}")


class Receiver(socketserver.BaseRequestHandler):
    def handle(self):
        receive(self.server.camera, self.request[0], "%s:%s" % self.client_address)


class OSCServer(socketserver.UDPServer):
    # Poll on the receiver thread to serialize all camera transactions.
    next_poll = 0

    def service_actions(self):
        if not self.camera or not self.camera.hid or time.monotonic() < self.next_poll:
            return
        try:
            mode = self.camera.vendor("mode")
            with lock:
                state.update(mode_state(mode))
        except OSError as exc:
            log(f"ERROR mode: {exc}")
        self.next_poll = time.monotonic() + 2


class GUI(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/":
            data = Path(__file__).with_name("index.html").read_bytes()
            mime = "text/html"
        elif self.path == "/state":
            with lock:
                data = json.dumps(dict(controls=CONTROLS, values=state, events=list(events),
                                       endpoint=self.server.endpoint)).encode()
            mime = "application/json"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        allowed = [f"{host}:{self.server.server_port}" for host in ("127.0.0.1", "localhost")]
        if (self.path != "/send" or self.headers.get("Host") not in allowed
                or self.headers.get("Origin") != "http://" + self.headers["Host"]
                or self.headers.get("Content-Type") != "application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 512:
                raise ValueError()
            body = json.loads(self.rfile.read(size))
            addr = body["address"]
            _, value = validate(addr, [body["value"]])
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.send_error(400)
        log(f"TX GUI → UDP {addr} {value}")
        self.server.client.send_message(addr, value)
        self.send_response(204)
        self.end_headers()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9000)
    parser.add_argument("--http", type=int, default=8080)
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(format="%(asctime)s %(message)s", level=logging.INFO)
    camera = None if args.mock else Pixy()
    if camera:
        log(f"PIXY {camera.video.name} {getattr(camera.hid, 'name', None)}")
        for key in CONTROLS:
            if key in ("tracking", "privacy"):
                continue
            try:
                state[key] = camera.uvc(key) if key in V4L else camera.vendor(key)
            except OSError as exc:
                log(f"ERROR {key} {exc}")

    with OSCServer((args.bind, args.port), Receiver) as udp, \
            HTTPServer(("127.0.0.1", args.http), GUI) as gui:
        udp.camera = camera
        gui.endpoint = ("SIMULATION" if args.mock else "PIXY") + f" · UDP {args.bind}:{args.port}"
        gui.client = SimpleUDPClient("127.0.0.1" if args.bind == "0.0.0.0" else args.bind, args.port)
        log(f"{gui.endpoint} · http://127.0.0.1:{args.http}")
        threading.Thread(target=gui.serve_forever, daemon=True).start()
        try:
            udp.serve_forever()
        except KeyboardInterrupt:
            gui.shutdown()


if __name__ == "__main__":
    main()
