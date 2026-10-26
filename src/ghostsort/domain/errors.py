"""Domain errors for GhostSort."""


class GhostSortError(Exception):
    """Base exception for all GhostSort errors."""
    pass


class SafetyError(GhostSortError):
    """Raised when an operation breaches safety policies."""
    pass


class ProtectedPathError(SafetyError):
    """Raised when an operation targets a protected system or application directory."""
    pass


class PathTraversalError(SafetyError):
    """Raised when a path escapes its approved root boundary."""
    pass


class ConflictError(SafetyError):
    """Raised when an unresolvable collision occurs."""
    pass


class StalePlanError(SafetyError):
    """Raised when source files have changed or disappeared since plan creation."""
    pass


class RecoveryError(GhostSortError):
    """Raised when an operation recovery cannot be completed safely."""
    pass


class ExtractionError(GhostSortError):
    """Raised when content extraction fails."""
    pass
