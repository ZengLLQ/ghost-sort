"""GhostSort domain enumerations."""
from enum import Enum


class FileCategory(str, Enum):
    DOCUMENTS_ACADEMIC = "Documents / Academic"
    DOCUMENTS_WORK = "Documents / Work"
    DOCUMENTS_FINANCE = "Documents / Finance"
    DOCUMENTS_PERSONAL = "Documents / Personal"
    DOCUMENTS_OTHER = "Documents / Other"

    IMAGES_PHOTOS = "Images / Photos"
    IMAGES_SCREENSHOTS = "Images / Screenshots"
    IMAGES_DESIGN = "Images / Design"
    IMAGES_OTHER = "Images / Other"

    VIDEO_RECORDINGS = "Video / Recordings"
    VIDEO_OTHER = "Video / Other"

    AUDIO_MUSIC = "Audio / Music"
    AUDIO_VOICE = "Audio / Voice Recordings"
    AUDIO_OTHER = "Audio / Other"

    ARCHIVES = "Archives"
    INSTALLERS = "Installers"
    DEV_SOURCE = "Development / Source Code"
    DEV_PROJECT = "Development / Project Files"
    TEMPORARY = "Temporary / Review"
    UNSORTED = "Unsorted / Unknown"


class ConfidenceBand(str, Enum):
    HIGH = "High"         # >= 0.85
    MEDIUM = "Medium"     # >= 0.50, < 0.85 (Needs Review)
    LOW = "Low"           # < 0.50 (Unsorted unless overridden)


class ConflictPolicy(str, Enum):
    SUGGEST_NAME = "suggest_name"
    SKIP = "skip"
    REQUEST_RESOLUTION = "request_resolution"


class OperationType(str, Enum):
    MOVE = "move"
    COPY = "copy"
    RENAME = "rename"


class OperationStatus(str, Enum):
    PLANNED = "planned"
    VALIDATED = "validated"
    APPROVED = "approved"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    INTERRUPTED = "interrupted"
    NEEDS_RECOVERY = "needs_recovery"
    RECOVERED = "recovered"
    RECOVERY_BLOCKED = "recovery_blocked"


class ScanStage(str, Enum):
    IDLE = "Idle"
    DISCOVERING = "Discovering files"
    METADATA = "Reading metadata"
    SIGNATURES = "Verifying signatures"
    HASHING = "Fingerprinting candidates"
    EXTRACTING = "Extracting content"
    CLASSIFYING = "Building classifications"
    INVENTORY = "Updating inventory"
    COMPLETED = "Scan completed"
    CANCELLED = "Scan cancelled"
    ERROR = "Scan error"
