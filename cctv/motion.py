from dataclasses import dataclass

import cv2
import numpy as np

from cctv.config import DetectionSettings


@dataclass(frozen=True)
class MotionResult:
    detected: bool
    contours: tuple
    mask: np.ndarray


class MotionDetector:
    def __init__(self, settings: DetectionSettings):
        blur = settings.blur_size
        if blur % 2 == 0:
            blur += 1
        self.blur_size = blur
        self.settings = settings
        self.subtractor = cv2.createBackgroundSubtractorMOG2(
            history=500, varThreshold=settings.sensitivity, detectShadows=True
        )
        self._candidate_frames = 0

    def detect(self, frame: np.ndarray) -> MotionResult:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (self.blur_size, self.blur_size), 0)
        mask = self.subtractor.apply(gray)
        mask = cv2.threshold(mask, 200, 255, cv2.THRESH_BINARY)[1]
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        mask = cv2.morphologyEx(mask, cv2.MORPH_DILATE, np.ones((5, 5), np.uint8), iterations=2)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        valid = tuple(contour for contour in contours if cv2.contourArea(contour) >= self.settings.min_area)
        self._candidate_frames = self._candidate_frames + 1 if valid else 0
        confirmed = self._candidate_frames >= self.settings.persistence_frames
        return MotionResult(confirmed, valid, mask)

    def reset(self) -> None:
        self._candidate_frames = 0
