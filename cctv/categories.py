import cv2


CATEGORIES = ("human", "pet", "vehicle", "unknown")


def classify_movement(contours, frame_shape) -> str:
    """Return a cautious geometry-only category; ambiguous motion remains unknown."""
    if not contours:
        return "unknown"

    height, width = frame_shape[:2]
    contour = max(contours, key=cv2.contourArea)
    x, y, box_width, box_height = cv2.boundingRect(contour)
    area_fraction = cv2.contourArea(contour) / max(1, width * height)
    aspect = box_width / max(1, box_height)
    height_fraction = box_height / max(1, height)

    if area_fraction < 0.003:
        return "unknown"
    if height_fraction >= 0.18 and aspect <= 0.72:
        return "human"
    if area_fraction >= 0.06 and aspect >= 1.55:
        return "vehicle"
    if 0.004 <= area_fraction <= 0.08 and 0.72 < aspect < 1.55:
        return "pet"
    return "unknown"
