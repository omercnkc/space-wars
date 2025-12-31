from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional, Tuple

import cv2
import numpy as np

from camera.camera import Camera
from camera.hand_detector import HandDetector


class Movement(Enum):
    LEFT = -1
    CENTER = 0
    RIGHT = 1


class Action(Enum):
    NONE = auto()
    FIRE = auto()
    SPECIAL = auto()


@dataclass
class InputState:
    movement: Movement
    action: Action
    hand_center_x: Optional[float] = None  # normalized [0,1]


class HandGestureInterpreter:
    """Heuristics to convert hand landmarks into movement/action signals."""

    LEFT_BOUND = 1 / 3
    RIGHT_BOUND = 2 / 3

    def interpret(self, landmarks) -> InputState:
        center_x = self._center_x(landmarks)
        movement = self._movement_from_center(center_x)
        action = self._action_from_landmarks(landmarks)
        return InputState(movement=movement, action=action, hand_center_x=center_x)

    def _center_x(self, landmarks) -> float:
        xs = [lm.x for lm in landmarks]
        return sum(xs) / len(xs)

    def _movement_from_center(self, center_x: float) -> Movement:
        if center_x < self.LEFT_BOUND:
            return Movement.LEFT
        if center_x > self.RIGHT_BOUND:
            return Movement.RIGHT
        return Movement.CENTER

    def _action_from_landmarks(self, landmarks) -> Action:
        thumb_extended = self._is_thumb_extended(landmarks)
        index_extended = self._is_finger_extended(landmarks, tip=8, pip=6)
        middle_extended = self._is_finger_extended(landmarks, tip=12, pip=10)
        ring_extended = self._is_finger_extended(landmarks, tip=16, pip=14)
        pinky_extended = self._is_finger_extended(landmarks, tip=20, pip=18)

        # Fist requires all fingers curled (thumb can be curled or neutral).
        is_fist = not any([index_extended, middle_extended, ring_extended, pinky_extended])

        return Action.FIRE if is_fist else Action.NONE

    def _is_finger_extended(self, landmarks, tip: int, pip: int) -> bool:
        return landmarks[tip].y < landmarks[pip].y

    def _is_thumb_extended(self, landmarks) -> bool:
        # Approximate by measuring tip distance to wrist vs pip distance.
        wrist = landmarks[0]
        tip = landmarks[4]
        pip = landmarks[2]
        tip_dist = np.hypot(tip.x - wrist.x, tip.y - wrist.y)
        pip_dist = np.hypot(pip.x - wrist.x, pip.y - wrist.y)
        return tip_dist > pip_dist


class HandInputController:
    """Runs hand tracking in the background and exposes latest state and frame."""

    def __init__(self):
        self.camera = Camera()
        self.detector = HandDetector()
        self.interpreter = HandGestureInterpreter()
        self.latest_state: Optional[InputState] = None
        self.latest_frame: Optional[np.ndarray] = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)

    def start(self) -> None:
        self.camera.start()
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=1)
        self.camera.release()

    def get_state(self) -> Optional[InputState]:
        return self.latest_state

    def get_frame(self) -> Optional[np.ndarray]:
        return self.latest_frame

    def _loop(self) -> None:
        while not self._stop.is_set():
            ret, frame = self.camera.read()
            if not ret or frame is None:
                time.sleep(0.01)
                continue

            result = self.detector.process(frame)
            state = None
            if result and getattr(result, "hand_landmarks", None):
                state = self.interpreter.interpret(result.hand_landmarks[0])
                annotated = self.detector.annotate(frame, result)
            else:
                annotated = frame.copy()

            self.latest_state = state
            self.latest_frame = self._annotate_zones(annotated)

    def _annotate_zones(self, frame: np.ndarray) -> np.ndarray:
        # Return camera frame without overlay guides.
        return frame
