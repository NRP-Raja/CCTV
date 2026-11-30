from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class DetectionSettings:
    sensitivity: int = 24
    min_area: int = 1200
    persistence_frames: int = 3
    quiet_seconds: float = 1.5
    blur_size: int = 21

    def to_dict(self) -> dict:
        return asdict(self)
