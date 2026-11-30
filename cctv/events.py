from enum import Enum


class EventState(str, Enum):
    IDLE = "IDLE"
    MOTION_CANDIDATE = "MOTION_CANDIDATE"
    RECORDING = "RECORDING"
    POST_EVENT = "POST_EVENT"
    FINALISING = "FINALISING"
    SAVED = "SAVED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class EventStateMachine:
    def __init__(self):
        self.state = EventState.IDLE
        self.motion_candidate_frames = 0

    def candidate(self, persistence_frames: int) -> bool:
        if self.state in (EventState.RECORDING, EventState.POST_EVENT):
            self.state = EventState.RECORDING
            return True
        self.motion_candidate_frames += 1
        if self.motion_candidate_frames >= persistence_frames:
            self.state = EventState.RECORDING
            return True
        self.state = EventState.MOTION_CANDIDATE
        return False

    def no_motion(self) -> bool:
        self.motion_candidate_frames = 0
        if self.state == EventState.RECORDING:
            self.state = EventState.POST_EVENT
        elif self.state == EventState.POST_EVENT:
            pass
        else:
            self.state = EventState.IDLE
        return False

    def finalise(self) -> None:
        self.state = EventState.FINALISING

    def save(self) -> None:
        self.state = EventState.SAVED

    def fail(self) -> None:
        self.state = EventState.FAILED

    def cancel(self) -> None:
        self.state = EventState.CANCELLED
