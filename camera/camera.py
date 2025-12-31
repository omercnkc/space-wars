from __future__ import annotations

import threading
import time
from typing import Optional, Tuple

import cv2
import numpy as np

from utils.contracts import FrameSource


class OpenCVCamera(FrameSource):
    """Thin OpenCV wrapper; responsible only for grabbing frames."""

    def __init__(self, index: int = 0, width: int = 1920, height: int = 1020):
        self.index = index
        self.width = width
        self.height = height
        self.cap = cv2.VideoCapture(index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    def start(self) -> None:
        if not self.cap.isOpened():
            self.cap.open(self.index)

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        return self.cap.read()

    def release(self) -> None:
        self.cap.release()


class ThreadedFrameSource(FrameSource):
    """Decorator that turns any FrameSource into a background reader."""

    def __init__(self, source: FrameSource):
        self.source = source
        self.lock = threading.Lock()
        self.frame: Optional[np.ndarray] = None
        self.running = False
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self.running:
            return
        self.source.start()
        self.running = True
        self._thread = threading.Thread(target=self._update, daemon=True)
        self._thread.start()

    def _update(self) -> None:
        while self.running:
            ret, frame = self.source.read()
            if not ret:
                time.sleep(0.01)
                continue
            with self.lock:
                self.frame = frame

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        with self.lock:
            frame_copy = None if self.frame is None else self.frame.copy()
        return frame_copy is not None, frame_copy

    def release(self) -> None:
        self.running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1)
        self.source.release()


class Camera(ThreadedFrameSource):
    """Default camera: OpenCV capture with threaded reading."""

    def __init__(self, index: int = 0, width: int = 1020, height: int = 720):
        super().__init__(OpenCVCamera(index=index, width=width, height=height))
