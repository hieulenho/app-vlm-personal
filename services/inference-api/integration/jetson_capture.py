"""Finite, headless physical-camera capture for the Jetson deployment."""
import threading
import time


class TimedCameraCapture:
    def __init__(self, capture, seconds, *, clock=time.monotonic):
        self.capture, self.seconds, self.clock = capture, seconds, clock
        self.started = None
        self.closed = threading.Event()

    def start_clock(self):
        if self.started is None:
            self.started = self.clock()

    def elapsed(self):
        return 0. if self.started is None else max(0., self.clock() - self.started)

    def read(self):
        if self.closed.is_set() or (self.started is not None and self.elapsed() >= self.seconds):
            return False, None
        return self.capture.read()

    def get(self, key):
        return self.capture.get(key)

    def release(self):
        self.closed.set()
        self.capture.release()
