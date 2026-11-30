from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class MotionZone:
    name: str
    x_pct: float
    y_pct: float
    width_pct: float
    height_pct: float
    mode: str = "include"

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("Zone name cannot be empty.")
        if self.mode not in {"include", "exclude"}:
            raise ValueError("Zone mode must be include or exclude.")
        if not (0 <= self.x_pct < 100 and 0 <= self.y_pct < 100):
            raise ValueError("Zone position must be within the frame.")
        if not (0 < self.width_pct <= 100 and 0 < self.height_pct <= 100):
            raise ValueError("Zone width and height must be between 0 and 100 percent.")
        if self.x_pct + self.width_pct > 100 or self.y_pct + self.height_pct > 100:
            raise ValueError("Zone must fit inside the frame.")


@dataclass(frozen=True)
class DetectionSettings:
    sensitivity: int = 5
    min_area_pct: float = 0.4
    persistence_frames: int = 3
    quiet_seconds: float = 1.5
    pre_roll_seconds: float = 2.0
    blur_size: int = 21
    zones: tuple[MotionZone, ...] = field(default_factory=tuple)

    def __post_init__(self):
        if not 1 <= self.sensitivity <= 10:
            raise ValueError("Sensitivity must be between 1 and 10.")
        if not 0.01 <= self.min_area_pct <= 20:
            raise ValueError("Minimum size must be between 0.01 and 20 percent of the frame.")
        if not 1 <= self.persistence_frames <= 15:
            raise ValueError("Confirmation frames must be between 1 and 15.")
        if not 0.5 <= self.quiet_seconds <= 10:
            raise ValueError("Quiet period must be between 0.5 and 10 seconds.")
        if not 0 <= self.pre_roll_seconds <= 10:
            raise ValueError("Pre-roll must be between 0 and 10 seconds.")
        if not 1 <= self.blur_size <= 101:
            raise ValueError("Blur size must be between 1 and 101.")
        if len(self.zones) > 10:
            raise ValueError("A maximum of 10 zones is supported.")

    @property
    def var_threshold(self) -> int:
        return 60 - (5 * self.sensitivity)

    def to_dict(self) -> dict:
        value = asdict(self)
        value["zones"] = [asdict(zone) for zone in self.zones]
        return value

    @classmethod
    def from_dict(cls, value: dict) -> "DetectionSettings":
        payload = dict(value)
        payload["zones"] = tuple(MotionZone(**zone) for zone in payload.get("zones", []))
        return cls(**payload)
