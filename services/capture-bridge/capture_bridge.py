"""Windows DirectShow to latest-frame MJPEG bridge; no image is written to disk."""
from __future__ import annotations

import argparse
from collections import deque
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

VERSION = "2026.10.27.1"
MAX_JPEG_BYTES = 16 * 1024 * 1024


def ffmpeg_path() -> Path:
    """Resolve only a bundled or explicitly configured binary, never shell code."""
    explicit = os.environ.get("VLM_CAPTURE_FFMPEG")
    if explicit:
        path = Path(explicit).resolve()
    else:
        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        path = base / "ffmpeg.exe"
    if not path.is_file():
        raise RuntimeError("Bundled FFmpeg is missing. Reinstall CaptureBridge from the published release.")
    return path


def process_options() -> dict:
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


def parse_devices(text: str) -> list[dict]:
    devices: list[dict] = []
    current: dict | None = None
    for line in text.splitlines():
        named = re.search(r'\] "(.*)" \((video|audio|none)\)\s*$', line)
        if named:
            current = {"name": named[1], "id": named[1], "type": "video" if named[2] == "none" else named[2],
                       "capabilities_confirmed": named[2] != "none"}
            if named[2] != "audio":
                devices.append(current)
            continue
        alternative = re.search(r'Alternative name "(.*)"\s*$', line)
        if alternative and current is not None:
            current["id"] = alternative[1]
    return devices


def list_devices(binary: Path) -> list[dict]:
    result = subprocess.run([str(binary), "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
                            capture_output=True, timeout=15, **process_options())
    message = result.stderr.decode("utf-8", errors="replace")
    if "Unknown input format" in message:
        raise RuntimeError("The bundled FFmpeg does not provide the Windows DirectShow input.")
    return parse_devices(message)


def resolve_device(requested: str, devices: list[dict]) -> dict:
    matching = [device for device in devices if requested in {device["id"], device["name"]}]
    if not matching:
        raise RuntimeError("Selected capture is disconnected or missing. Use --list-devices and select its stable id.")
    if len(matching) > 1:
        raise RuntimeError("Several devices have this name. Select the stable id from --list-devices.")
    return matching[0]


class JpegParser:
    """Split an image2pipe stream while enforcing a finite input buffer."""
    def __init__(self):
        self.buffer = bytearray()

    def feed(self, data: bytes) -> list[bytes]:
        self.buffer.extend(data)
        frames: list[bytes] = []
        while True:
            start = self.buffer.find(b"\xff\xd8")
            if start < 0:
                self.buffer[:] = self.buffer[-1:] if self.buffer.endswith(b"\xff") else b""
                break
            if start:
                del self.buffer[:start]
            end = self.buffer.find(b"\xff\xd9", 2)
            if end < 0:
                if len(self.buffer) > MAX_JPEG_BYTES:
                    self.buffer.clear()
                    raise ValueError("JPEG exceeds the maximum supported frame size.")
                break
            frames.append(bytes(self.buffer[:end + 2]))
            del self.buffer[:end + 2]
        return frames


def jpeg_size(jpeg: bytes) -> tuple[int, int] | None:
    """Read JPEG SOF dimensions without decoding or retaining another frame."""
    offset = 2
    while offset + 9 <= len(jpeg):
        if jpeg[offset] != 255:
            return None
        marker = jpeg[offset + 1]
        if marker in {0xD9, 0xDA}:
            return None
        length = int.from_bytes(jpeg[offset + 2:offset + 4], "big")
        if length < 2:
            return None
        if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
            return int.from_bytes(jpeg[offset + 7:offset + 9], "big"), int.from_bytes(jpeg[offset + 5:offset + 7], "big")
        offset += length + 2
    return None


@dataclass
class Settings:
    device: str
    host: str = "127.0.0.1"
    port: int = 18090
    width: int = 1280
    height: int = 720
    fps: float = 30.0
    reconnect_seconds: float = 2.0
    stale_seconds: float = 5.0
    control_token: str = ""
    test_pattern: bool = False
    instance_id: str = ""


class Capture:
    def __init__(self, settings: Settings, binary: Path):
        self.settings, self.binary = settings, binary
        self.stop = threading.Event()
        self.changed = threading.Condition()
        self.latest: tuple[int, float, bytes] | None = None
        self.frame_size: tuple[int, int] | None = None
        self.started = time.monotonic()
        self.frames = 0
        self.reconnects = 0
        self.clients = 0
        self.state = "starting"
        self.last_error: str | None = None
        self.selected: dict | None = None
        self.process: subprocess.Popen | None = None
        self.logs: deque[str] = deque(maxlen=12)
        self.worker = threading.Thread(target=self.run, name="capture-source", daemon=True)

    def publish(self, jpeg: bytes):
        with self.changed:
            self.frames += 1
            self.latest = self.frames, time.monotonic(), jpeg
            self.frame_size = jpeg_size(jpeg)
            self.state = "streaming"
            self.last_error = None
            self.changed.notify_all()

    def health(self) -> dict:
        with self.changed:
            age = time.monotonic() - self.latest[1] if self.latest else None
            healthy = self.state == "streaming" and age is not None and age < self.settings.stale_seconds
            return {
                "version": VERSION, "success": healthy, "state": self.state,
                "instance_id": self.settings.instance_id, "pid": os.getpid(),
                "source_kind": "test-pattern" if self.settings.test_pattern else "DirectShow",
                "device": self.selected or {"id": self.settings.device},
                "width": self.settings.width, "height": self.settings.height,
                "requested_width": self.settings.width, "requested_height": self.settings.height,
                "actual_width": self.frame_size[0] if self.frame_size else None,
                "actual_height": self.frame_size[1] if self.frame_size else None,
                "requested_source_fps": self.settings.fps,
                "observed_bridge_fps": round(self.frames / max(.001, time.monotonic() - self.started), 3),
                "frames_received": self.frames, "clients": self.clients,
                "latest_frame_age_ms": round(age * 1000, 1) if age is not None else None,
                "buffering": "latest-frame-only", "retained_frames": int(self.latest is not None),
                "reconnects": self.reconnects, "last_error": self.last_error,
                "diagnostics": list(self.logs) if not healthy else [],
            }

    def _read_stderr(self, proc: subprocess.Popen):
        if proc.stderr is not None:
            for line in iter(proc.stderr.readline, b""):
                decoded = line.decode("utf-8", errors="replace").strip()
                if decoded:
                    self.logs.append(decoded[-1500:])

    def _read_frames(self, proc: subprocess.Popen):
        parser = JpegParser()
        try:
            while not self.stop.is_set() and proc.stdout is not None:
                chunk = proc.stdout.read1(65536)
                if not chunk:
                    break
                for jpeg in parser.feed(chunk):
                    self.publish(jpeg)
        except (OSError, ValueError) as error:
            self.last_error = str(error)

    def command(self) -> list[str]:
        args = [str(self.binary), "-hide_banner", "-loglevel", "warning", "-nostdin"]
        if self.settings.test_pattern:
            args += ["-re", "-f", "lavfi", "-i", f"testsrc2=size={self.settings.width}x{self.settings.height}:rate={self.settings.fps}"]
        else:
            self.selected = resolve_device(self.settings.device, list_devices(self.binary))
            args += ["-f", "dshow", "-rtbufsize", "4M", "-video_size", f"{self.settings.width}x{self.settings.height}",
                     "-framerate", str(self.settings.fps), "-i", "video=" + self.selected["id"]]
        return args + ["-an", "-threads", "1", "-c:v", "mjpeg", "-q:v", "4", "-f", "image2pipe", "pipe:1"]

    @staticmethod
    def _terminate(proc: subprocess.Popen | None):
        if proc is None:
            return
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)
        for stream in (proc.stdout, proc.stderr):
            if stream is not None:
                stream.close()

    def run(self):
        while not self.stop.is_set():
            proc = None
            reader = None
            try:
                self.state = "connecting"
                self.logs.clear()
                proc = subprocess.Popen(self.command(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, **process_options())
                self.process = proc
                threading.Thread(target=self._read_stderr, args=(proc,), daemon=True).start()
                reader = threading.Thread(target=self._read_frames, args=(proc,), daemon=True)
                reader.start()
                launched = time.monotonic()
                while not self.stop.wait(.2):
                    if proc.poll() is not None:
                        raise RuntimeError("Capture process stopped: " + (self.logs[-1] if self.logs else str(proc.returncode)))
                    recent = self.latest[1] if self.latest and self.latest[1] >= launched else launched
                    if time.monotonic() - recent > self.settings.stale_seconds:
                        raise RuntimeError("No new capture frames. Check HDMI signal, selected format and whether another app owns the device.")
            except Exception as error:
                self.last_error = str(error)
                self.state = "disconnected"
                self.reconnects += 1
            finally:
                self._terminate(proc)
                if reader:
                    reader.join(timeout=2)
                self.process = None
            self.stop.wait(self.settings.reconnect_seconds)
        self.state = "stopped"
        with self.changed:
            self.changed.notify_all()

    def close(self):
        self.stop.set()
        with self.changed:
            self.changed.notify_all()
        self._terminate(self.process)
        self.worker.join(timeout=5)


class BridgeServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def handler_for(capture: Capture):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def json_response(self, status: int, payload: dict):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/health":
                return self.json_response(200, capture.health())
            if path == "/devices":
                try:
                    devices = list_devices(capture.binary)
                    return self.json_response(200, {"devices": devices, "version": VERSION})
                except Exception as error:
                    return self.json_response(503, {"error": str(error)})
            if path != "/stream.mjpg":
                return self.json_response(404, {"error": "Unknown endpoint"})
            self.connection.settimeout(5)
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            last = 0
            with capture.changed:
                capture.clients += 1
            try:
                while not capture.stop.is_set():
                    with capture.changed:
                        capture.changed.wait_for(lambda: capture.stop.is_set() or (capture.latest and capture.latest[0] != last), timeout=1)
                        current = capture.latest
                    if not current or current[0] == last:
                        continue
                    last, stamp, jpeg = current
                    if time.monotonic() - stamp >= capture.settings.stale_seconds:
                        continue
                    self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(jpeg)).encode() +
                                     b"\r\nX-Frame-Id: " + str(last).encode() + b"\r\n\r\n" + jpeg + b"\r\n")
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionError, TimeoutError, OSError):
                pass
            finally:
                with capture.changed:
                    capture.clients -= 1

        def do_POST(self):
            import hmac
            token = capture.settings.control_token
            if urlsplit(self.path).path != "/stop" or not token:
                return self.json_response(404, {"error": "Unknown endpoint"})
            if not hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + token):
                return self.json_response(403, {"error": "Invalid control token"})
            self.json_response(200, {"success": True, "state": "stopping"})
            threading.Thread(target=self.server.shutdown, daemon=True).start()

        def log_message(self, *args):
            pass
    return Handler


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="VLM CaptureBridge: Windows capture to latest-frame MJPEG")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--licenses", action="store_true", help="Print bundled third-party notices and license texts")
    parser.add_argument("--list-devices", action="store_true")
    parser.add_argument("--list-formats", action="store_true")
    parser.add_argument("--device", default="", help="Stable DirectShow id from --list-devices, or an exact unique friendly name")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18090)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--fps", type=float, default=30)
    parser.add_argument("--control-token", default="")
    parser.add_argument("--instance-id", default="", help="Installer instance identity reflected by /health")
    parser.add_argument("--pid-file", default="", help="Absolute per-install PID file for lifecycle management")
    parser.add_argument("--reconnect-seconds", type=float, default=2)
    parser.add_argument("--stale-seconds", type=float, default=5)
    parser.add_argument("--test-pattern", action="store_true", help="Explicit synthetic test source; never a hardware validation")
    args = parser.parse_args(argv)
    if args.licenses:
        folder = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "licenses"
        if not folder.is_dir():
            parser.error("License resources are available in the packaged executable and vendor build inputs")
        for path in sorted(folder.iterdir()):
            if path.is_file():
                print("\n===== " + path.name + " =====\n" + path.read_text(encoding="utf-8", errors="replace"))
        return 0
    if not 1 <= args.port <= 65535 or not 1 <= args.width <= 7680 or not 1 <= args.height <= 4320 or not 0 < args.fps <= 240:
        parser.error("Invalid port, size or frame rate")
    if args.reconnect_seconds < .2 or args.stale_seconds < 1:
        parser.error("Reconnect delay must be >= .2s; stale timeout must be >= 1s")
    try:
        binary = ffmpeg_path()
        if args.list_devices:
            print(json.dumps({"version": VERSION, "devices": list_devices(binary)}, ensure_ascii=False))
            return 0
        if not args.device and not args.test_pattern:
            parser.error("Choose --device from --list-devices. Capture is never started implicitly.")
        if args.list_formats:
            device = resolve_device(args.device, list_devices(binary))
            result = subprocess.run([str(binary), "-hide_banner", "-list_options", "true", "-f", "dshow", "-i", "video=" + device["id"]],
                                    capture_output=True, timeout=20, **process_options())
            print(json.dumps({"device": device, "formats": result.stderr.decode("utf-8", errors="replace")}, ensure_ascii=False))
            return 0
        capture = Capture(Settings(**{key: getattr(args, key) for key in Settings.__dataclass_fields__}), binary)
        server = BridgeServer((args.host, args.port), handler_for(capture))
        pid_file = Path(args.pid_file) if args.pid_file else None
        if pid_file is not None:
            if not pid_file.is_absolute():
                raise ValueError("--pid-file must be an absolute path")
            pid_file.parent.mkdir(parents=True, exist_ok=True)
            pid_file.write_text(str(os.getpid()), encoding="ascii")
        capture.worker.start()
        def shutdown(*_):
            threading.Thread(target=server.shutdown, daemon=True).start()
        signal.signal(signal.SIGINT, shutdown)
        if hasattr(signal, "SIGTERM"):
            signal.signal(signal.SIGTERM, shutdown)
        print(json.dumps({"version": VERSION, "url": f"http://{args.host}:{args.port}/stream.mjpg", "source_kind": "test-pattern" if args.test_pattern else "DirectShow"}), flush=True)
        try:
            server.serve_forever(poll_interval=.2)
        finally:
            capture.close()
            server.server_close()
            if pid_file is not None and pid_file.exists() and pid_file.read_text(encoding="ascii").strip() == str(os.getpid()):
                pid_file.unlink()
        return 0
    except Exception as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
