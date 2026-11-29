"""A file used as a clocked camera: retain the latest frame, never slow the clock."""
import threading
import time


class ReconnectingCapture:
    """Retry an interrupted live source without keeping old frames in a queue."""
    def __init__(self, capture, opener, directory, report, *, retry_seconds=30.,
                 clock=time.monotonic, sleep=time.sleep):
        self.capture, self.opener, self.directory, self.report = capture, opener, directory, report
        self.retry_seconds, self.clock, self.sleep = retry_seconds, clock, sleep
        self.closed = threading.Event()
        self.error = None
        self.reconnecting = False
        self.dimensions = tuple(int(capture.get(key) or 0) for key in (3, 4))
        self.last_status = None

    def status(self, state, detail):
        if state != self.last_status:
            self.report({"status": state, "detail": detail, "updated_at": time.time()})
            self.last_status = state

    def stopped(self):
        return self.closed.is_set() or (self.directory / "stop").exists()

    def fail(self, detail):
        self.error = detail
        self.status("failed", detail)

    def read(self):
        started = self.clock()
        while not self.stopped():
            try:
                ok, frame = self.capture.read() if self.capture is not None else (False, None)
            except Exception:
                ok, frame = False, None
            if ok:
                self.reconnecting = False
                self.status("connected", "Đang nhận hình từ nguồn trên máy xử lý.")
                return True, frame
            self.reconnecting = True
            self.status("reconnecting", "Mất hình; đang thử kết nối lại USB capture/CaptureBridge. Kiểm tra HDMI và thiết bị đang bị chiếm.")
            if self.clock() - started >= self.retry_seconds:
                self.fail("Không nhận được hình sau thời gian kết nối lại. Kiểm tra tín hiệu HDMI, USB, định dạng capture hoặc URL CaptureBridge rồi bắt đầu phiên mới.")
                break
            if self.capture is not None:
                self.capture.release()
                self.capture = None
            self.sleep(.5)
            if self.stopped():
                break
            try:
                reopened = self.opener()
                if reopened is not None:
                    if self.stopped():
                        reopened.release()
                        break
                    dimensions = tuple(int(reopened.get(key) or 0) for key in (3, 4))
                    if dimensions != self.dimensions:
                        reopened.release()
                        self.fail("Nguồn đã đổi độ phân giải. Chọn định dạng ổn định rồi bắt đầu phiên mới.")
                        break
                    self.capture = reopened
            except Exception:
                self.capture = None
        return False, None

    def get(self, key):
        capture = self.capture
        return capture.get(key) if capture is not None else 0

    def release(self):
        self.closed.set()
        capture = self.capture
        if capture is not None:
            capture.release()


def reconnecting_reader_class(original):
    class ReconnectingReader(original):
        def read_after(self, sequence, *, timeout_seconds):
            deadline = time.monotonic() + self._capture.retry_seconds
            while not self._capture.stopped():
                result = super().read_after(sequence, timeout_seconds=min(timeout_seconds, .5))
                if result[0] or self._capture.error is not None:
                    return result
                if time.monotonic() >= deadline:
                    self._capture.fail("Nguồn hình không trả khung mới trong thời gian chờ. Kiểm tra HDMI, USB capture hoặc kết nối CaptureBridge.")
                    return False, sequence, None
            return False, sequence, None
    return ReconnectingReader


class PacedFileCapture:
    def __init__(self, capture, directory, *, clock=time.monotonic, sleep=time.sleep):
        import cv2
        self.capture, self.directory = capture, directory
        self.fps = float(capture.get(cv2.CAP_PROP_FPS) or 30)
        self.clock, self.sleep = clock, sleep
        self.started = None
        self.paused_seconds = 0.
        self.index = 0
        self.closed = threading.Event()

    def start_clock(self):
        self.started = self.clock()

    def read(self):
        if self.started is not None:
            target = self.index / self.fps
            while not self.closed.is_set() and not (self.directory / "stop").exists():
                if (self.directory / "pause").exists():
                    pause_start = self.clock()
                    while (self.directory / "pause").exists() and not self.closed.is_set() and not (self.directory / "stop").exists():
                        self.sleep(.01)
                    self.paused_seconds += self.clock() - pause_start
                remaining = target - self.elapsed()
                if remaining <= 0:
                    break
                self.sleep(min(remaining, .01))
        if self.closed.is_set() or (self.directory / "stop").exists():
            return False, None
        ok, frame = self.capture.read()
        if ok:
            self.index += 1
        return ok, frame

    def elapsed(self):
        return 0. if self.started is None else max(0., self.clock() - self.started - self.paused_seconds)

    def age_ms(self, frame_index):
        return max(0., (self.elapsed() - (frame_index - 1) / self.fps) * 1000)

    def get(self, key):
        return self.capture.get(key)

    def release(self):
        self.closed.set()
        self.capture.release()


def file_reader_class(original):
    class PrimedFileReader(original):
        """Warm the detector on frame 1 before starting the demo source clock."""
        def start(self):
            self._primed = False
            self._started_thread = False

        def read_after(self, sequence, *, timeout_seconds):
            if not self._primed:
                ok, self._frame = self._capture.read()
                self._sequence = 1 if ok else 0
                self._primed = True
                return ok, self._sequence, self._frame
            return super().read_after(sequence, timeout_seconds=timeout_seconds)

        def latest(self):
            if not self._started_thread:
                self._capture.start_clock()
                super().start()
                self._started_thread = True
            return super().latest()

        def release(self):
            if self._started_thread:
                super().release()
            else:
                self._capture.release()
    return PrimedFileReader
