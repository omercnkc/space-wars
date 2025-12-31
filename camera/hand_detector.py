from __future__ import annotations

from pathlib import Path
from typing import Any, Optional, Sequence
from urllib.request import urlretrieve

import cv2
import mediapipe as mp
import numpy as np

from utils.contracts import FrameAnnotator, FrameProcessor


MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)


class HandDetector(FrameProcessor, FrameAnnotator):
    """Processes frames with MediaPipe Tasks and annotates landmarks."""

    def __init__(
        self,
        max_hands: int = 1,
        detection_conf: float = 0.7,
        tracking_conf: float = 0.7,
        model_path: Optional[str] = None,
    ):
        self.model_path = Path(model_path) if model_path else Path(__file__).with_name("hand_landmarker.task")
        self._ensure_model()

        BaseOptions = mp.tasks.BaseOptions
        HandLandmarker = mp.tasks.vision.HandLandmarker
        HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
        VisionRunningMode = mp.tasks.vision.RunningMode

        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(self.model_path)),
            running_mode=VisionRunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=detection_conf,
            min_hand_presence_confidence=detection_conf,
            min_tracking_confidence=tracking_conf,
        )
        self.landmarker = HandLandmarker.create_from_options(options)
        self.connections = mp.tasks.vision.HandLandmarksConnections.HAND_CONNECTIONS
        self._timestamp_ms = 0

    def _ensure_model(self) -> None:
        if self.model_path.exists():
            return
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        urlretrieve(MODEL_URL, self.model_path)

    def process(self, frame: np.ndarray) -> Any:
        self._timestamp_ms += 1  # timestamps must be monotonically increasing for video mode
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        return self.landmarker.detect_for_video(mp_image, self._timestamp_ms)

    def annotate(self, frame: np.ndarray, result: Any) -> np.ndarray:
        annotated = frame.copy()
        if not result or not getattr(result, "hand_landmarks", None):
            return annotated
        for hand_landmarks in result.hand_landmarks:
            self._draw_hand(annotated, hand_landmarks)
        return annotated

    def detect(self, frame: np.ndarray) -> Any:
        """Compatibility wrapper for older call sites."""
        return self.process(frame)

    def draw(self, frame: np.ndarray, hand_landmarks: Sequence[Any]) -> None:
        """Compatibility wrapper for older call sites."""
        self._draw_hand(frame, hand_landmarks)

    def _draw_hand(self, frame: np.ndarray, hand_landmarks: Sequence[Any]) -> None:
        h, w, _ = frame.shape
        for connection in self.connections:
            start = hand_landmarks[connection.start]
            end = hand_landmarks[connection.end]
            cv2.line(
                frame,
                (int(start.x * w), int(start.y * h)),
                (int(end.x * w), int(end.y * h)),
                (0, 255, 0),
                2,
            )
        for landmark in hand_landmarks:
            cv2.circle(frame, (int(landmark.x * w), int(landmark.y * h)), 4, (0, 0, 255), -1)
