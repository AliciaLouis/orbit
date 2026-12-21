"""SHARED errors."""


class MemoryBrainError(Exception):
    """Base class for all app errors."""


class NotFoundError(MemoryBrainError):
    pass


class InvalidRequestError(MemoryBrainError):
    pass
