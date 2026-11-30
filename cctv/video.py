from dataclasses import dataclass
from pathlib import Path

import cv2


SUPPORTED_SUFFIXES = {".avi", ".mp4", ".mov", ".mkv", ".webm"}
MAX_FILE_BYTES = 2 * 1024 * 1024 * 1024


@dataclass(frozen=True)
class VideoInfo:
    width: int
    height: int
    fps: float
    frame_count: int


def validate_video(path: Path, max_bytes: int = MAX_FILE_BYTES) -> VideoInfo:
    path = path.resolve()
    if not path.is_file():
        raise ValueError("The selected file does not exist.")
    if path.suffix.lower() not in SUPPORTED_SUFFIXES:
        raise ValueError("Unsupported format. Use MP4, AVI, MOV, MKV or WebM.")
    if path.stat().st_size == 0:
        raise ValueError("The selected file is empty.")
    if path.stat().st_size > max_bytes:
        raise ValueError("The selected file exceeds the 2 GB upload limit.")

    capture = cv2.VideoCapture(str(path))
    try:
        if not capture.isOpened():
            raise ValueError("OpenCV could not open this video or codec.")
        ok, _ = capture.read()
        if not ok:
            raise ValueError("The video contains no decodable frames.")
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        if width <= 0 or height <= 0:
            raise ValueError("The video dimensions are invalid.")
        if fps <= 0 or fps >= 1000:
            fps = 25.0
    finally:
        capture.release()

    return VideoInfo(width, height, fps, frame_count)
