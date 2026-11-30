import cv2
import numpy as np

from cctv.config import MotionZone


def build_zone_mask(frame_shape, zones: tuple[MotionZone, ...]) -> np.ndarray:
    height, width = frame_shape[:2]
    included = [zone for zone in zones if zone.mode == "include"]
    excluded = [zone for zone in zones if zone.mode == "exclude"]
    mask = np.full((height, width), 255 if not included else 0, dtype=np.uint8)

    def bounds(zone: MotionZone):
        x1 = round(zone.x_pct * width / 100)
        y1 = round(zone.y_pct * height / 100)
        x2 = round((zone.x_pct + zone.width_pct) * width / 100)
        y2 = round((zone.y_pct + zone.height_pct) * height / 100)
        return x1, y1, min(width, max(x1 + 1, x2)), min(height, max(y1 + 1, y2))

    for zone in included:
        x1, y1, x2, y2 = bounds(zone)
        cv2.rectangle(mask, (x1, y1), (x2, y2), 255, thickness=-1)
    for zone in excluded:
        x1, y1, x2, y2 = bounds(zone)
        cv2.rectangle(mask, (x1, y1), (x2, y2), 0, thickness=-1)
    return mask


def matching_zone(contour, frame_shape, zones: tuple[MotionZone, ...]) -> str | None:
    if not zones:
        return None
    height, width = frame_shape[:2]
    x, y, box_width, box_height = cv2.boundingRect(contour)
    center_x = (x + box_width / 2) * 100 / width
    center_y = (y + box_height / 2) * 100 / height
    included = [zone for zone in zones if zone.mode == "include"]
    candidates = included or [zone for zone in zones if zone.mode == "exclude"]
    for zone in candidates:
        if (
            zone.x_pct <= center_x <= zone.x_pct + zone.width_pct
            and zone.y_pct <= center_y <= zone.y_pct + zone.height_pct
        ):
            return zone.name
    return "Outside monitored zones" if included else "Whole frame"


def draw_zone_outlines(frame: np.ndarray, zones: tuple[MotionZone, ...]) -> np.ndarray:
    height, width = frame.shape[:2]
    for zone in zones:
        x1 = round(zone.x_pct * width / 100)
        y1 = round(zone.y_pct * height / 100)
        x2 = round((zone.x_pct + zone.width_pct) * width / 100)
        y2 = round((zone.y_pct + zone.height_pct) * height / 100)
        color = (150, 150, 150) if zone.mode == "include" else (100, 100, 100)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 1)
        cv2.putText(
            frame,
            zone.name,
            (x1 + 3, max(12, y1 + 14)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            color,
            1,
            cv2.LINE_AA,
        )
    return frame
