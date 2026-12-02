from dataclasses import dataclass
import logging
import math
import queue
from pathlib import Path
import sys
import threading
from typing import Protocol

import cv2
import numpy as np


SUPPORTED_SUFFIXES = {".avi", ".mp4", ".mov", ".mkv", ".webm"}
MAX_FILE_BYTES = 2 * 1024 * 1024 * 1024


@dataclass(frozen=True)
class VideoInfo:
    width: int
    height: int
    fps: float
    frame_count: int
    fps_estimated: bool = False


class FrameSource(Protocol):
    info: VideoInfo
    is_live: bool

    @property
    def dropped_frames(self) -> int: ...

    def read(self) -> tuple[bool, np.ndarray | None]: ...

    def close(self) -> None: ...


class FileFrameSource:
    is_live = False

    def __init__(self, path: Path):
        self.capture = cv2.VideoCapture(str(path.resolve()))
        if not self.capture.isOpened():
            self.capture.release()
            raise ValueError("Could not open the video.")
        fps = float(self.capture.get(cv2.CAP_PROP_FPS))
        fps_estimated = not math.isfinite(fps) or fps <= 0 or fps >= 1000
        if fps_estimated:
            fps = 25.0
        self.info = VideoInfo(
            width=int(self.capture.get(cv2.CAP_PROP_FRAME_WIDTH)),
            height=int(self.capture.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            fps=fps,
            frame_count=int(self.capture.get(cv2.CAP_PROP_FRAME_COUNT)),
            fps_estimated=fps_estimated,
        )

    @property
    def dropped_frames(self) -> int:
        return 0

    def read(self):
        return self.capture.read()

    def close(self) -> None:
        self.capture.release()


class CameraFrameSource:
    """Capture the latest local-camera frame and count frames replaced before processing."""

    is_live = True
    _frame_wait_seconds = 2.0
    _startup_wait_seconds = 5.0

    def __init__(self, device_index: int):
        if device_index < 0:
            raise ValueError("Camera index must be zero or greater.")

        self._frames: queue.Queue[np.ndarray] = queue.Queue(maxsize=1)
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._release_lock = threading.Lock()
        self._dropped_frames = 0
        self._error: str | None = None
        self._released = False
        self._first_frame: np.ndarray | None = None
        self._capture = self._open_capture(device_index)
        self._reader = threading.Thread(
            target=self._capture_frames,
            name=f"cctv-camera-{device_index}",
            daemon=True,
        )

        try:
            self._capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self._reader.start()
            first_frame = self._frames.get(timeout=self._startup_wait_seconds)
        except queue.Empty:
            error = self.error or "The camera opened but did not produce a frame."
            self.close()
            raise ValueError(error)
        except Exception:
            self.close()
            raise

        try:
            self._first_frame = first_frame
            height, width = first_frame.shape[:2]
            fps = float(self._capture.get(cv2.CAP_PROP_FPS))
            fps_estimated = not math.isfinite(fps) or fps <= 0 or fps >= 1000
            if fps_estimated:
                fps = 25.0
            self.info = VideoInfo(
                width=width,
                height=height,
                fps=fps,
                frame_count=0,
                fps_estimated=fps_estimated,
            )
        except Exception:
            self.close()
            raise

    @staticmethod
    def _open_capture(device_index: int) -> cv2.VideoCapture:
        capture = None
        if sys.platform == "win32":
            capture = cv2.VideoCapture(device_index, cv2.CAP_DSHOW)
            if capture.isOpened():
                return capture
            capture.release()

        capture = cv2.VideoCapture(device_index)
        if not capture.isOpened():
            capture.release()
            raise ValueError(
                f"Could not open camera {device_index}. Check that it is connected, "
                "available to desktop apps and not in use by another application."
            )
        return capture

    @property
    def dropped_frames(self) -> int:
        with self._lock:
            return self._dropped_frames

    @property
    def error(self) -> str | None:
        with self._lock:
            return self._error

    def read(self) -> tuple[bool, np.ndarray | None]:
        if self._first_frame is not None:
            frame, self._first_frame = self._first_frame, None
            return True, frame

        try:
            return True, self._frames.get(timeout=self._frame_wait_seconds)
        except queue.Empty:
            if not self._stop.is_set():
                self._set_error("The camera stopped producing frames.")
                self._stop.set()
                self._release_capture()
            return False, None

    def close(self) -> None:
        self._stop.set()
        self._release_capture()
        if self._reader.is_alive() and threading.current_thread() is not self._reader:
            self._reader.join(timeout=self._frame_wait_seconds)
            if self._reader.is_alive():
                logging.getLogger("cctv.video").error(
                    "Camera capture thread did not stop after releasing the device."
                )

    def _capture_frames(self) -> None:
        try:
            while not self._stop.is_set():
                ok, frame = self._capture.read()
                if not ok:
                    if not self._stop.is_set():
                        self._set_error(
                            "The camera stopped returning frames. Check its connection and permissions."
                        )
                    break
                try:
                    self._frames.put_nowait(frame)
                except queue.Full:
                    try:
                        self._frames.get_nowait()
                    except queue.Empty:
                        pass
                    with self._lock:
                        self._dropped_frames += 1
                    self._frames.put_nowait(frame)
        except cv2.error:
            if not self._stop.is_set():
                self._set_error("Camera capture failed. Check the connection and permissions.")
                logging.getLogger("cctv.video").exception("Camera capture failed")
        except Exception:
            if not self._stop.is_set():
                self._set_error("Camera capture failed unexpectedly.")
                logging.getLogger("cctv.video").exception("Unexpected camera capture failure")
        finally:
            self._stop.set()
            self._release_capture()

    def _set_error(self, message: str) -> None:
        with self._lock:
            self._error = message

    def _release_capture(self) -> None:
        with self._release_lock:
            if not self._released:
                self._capture.release()
                self._released = True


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
        fps_estimated = not math.isfinite(fps) or fps <= 0 or fps >= 1000
        if fps_estimated:
            fps = 25.0
    finally:
        capture.release()

    return VideoInfo(width, height, fps, frame_count, fps_estimated)
