from enum import Enum
from uuid import uuid4


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    ERROR = "error"
    COMPLETE = "complete"

class Job:
    def __init__(self, sequence: str, nanoparticle):
        self.id = str(uuid4())
        self.status = JobStatus.QUEUED
        self.details = ""
        self.sequence = sequence
        self.output = {}
        self.progress = 0
        self.nanoparticle = "None"

    def to_dict(self):
        return {
            "id": self.id,
            "status": self.status,
            "details": self.details,
            "output": self.output,
            "progress": self.progress,
            "nanoparticle": self.nanoparticle
        }