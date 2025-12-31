from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional, Tuple

import numpy as np


class FrameSource(ABC):
    """Source of video frames."""

    @abstractmethod
    def start(self) -> None:
        """Begin streaming frames (no-op if already started)."""

    @abstractmethod
    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Return (success, frame). Frame is a numpy array in BGR format."""

    @abstractmethod
    def release(self) -> None:
        """Release any resources held by the source."""


class FrameProcessor(ABC):
    """Processes a single frame and returns an inference result."""

    @abstractmethod
    def process(self, frame: np.ndarray) -> Any:
        """Run inference on the given frame."""


class FrameAnnotator(ABC):
    """Annotates frames with a processing result."""

    @abstractmethod
    def annotate(self, frame: np.ndarray, result: Any) -> np.ndarray:
        """Return an annotated copy of the frame."""
