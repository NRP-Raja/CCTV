from dataclasses import dataclass

import cv2
import numpy as np

from cctv.config import DetectionSettings
from cctv.zones import build_zone_mask, matching_zone


@dataclass(frozen=True)
class MotionResult:
    detected: bool
    contours: tuple
    mask: np.ndarray
    zone: str | None


class MotionDetector:
    def __init__(self, settings: DetectionSettings):
        blur = settings.blur_size + (settings.blur_size % 2 == 0)
        self.blur_size = blur
        self.settings = settings
        self.subtractor = cv2.createBackgroundSubtractorMOG2(
            history=500, varThreshold=settings.var_threshold, detectShadows=True
        )
        self._primed = False
        self.minimum_area = 0

    def detect(self, frame: np.ndarray) -> MotionResult:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (self.blur_size, self.blur_size), 0)
        if not self._primed:
            self.subtractor.apply(gray, learningRate=1.0)
            self._primed = True
            return MotionResult(False, (), np.zeros(gray.shape, dtype=np.uint8), None)
        mask = self.subtractor.apply(gray)
        mask = cv2.threshold(mask, 200, 255, cv2.THRESH_BINARY)[1]
        zone_mask = build_zone_mask(frame.shape, self.settings.zones)
        mask = cv2.bitwise_and(mask, zone_mask)
        minimum_area = max(
            1,
            int(frame.shape[0] * frame.shape[1] * self.settings.min_area_pct / 100),
        )
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        mask = cv2.morphologyEx(
            mask, cv2.MORPH_DILATE, np.ones((5, 5), np.uint8), iterations=2
        )
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        valid = tuple(contour for contour in contours if cv2.contourArea(contour) >= minimum_area)
        zone = matching_zone(max(valid, key=cv2.contourArea), frame.shape, self.settings.zones) if valid else None
        return MotionResult(bool(valid), valid, mask, zone)

    def reset(self) -> None:
        self.subtractor = cv2.createBackgroundSubtractorMOG2(
            history=500, varThreshold=self.settings.var_threshold, detectShadows=True
        )
        self._primed = False
