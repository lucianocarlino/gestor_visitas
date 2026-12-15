class ServiceError(Exception):
    """Base exception for semantic service-layer failures."""


class PersistenceNotImplementedError(ServiceError):
    """Raised while the repository/database adapter is not connected."""

    def __init__(self, operation: str) -> None:
        super().__init__(f"Persistence operation not implemented: {operation}")
        self.operation = operation


class EntityNotFoundError(ServiceError):
    """Raised when a required domain entity does not exist."""


class DomainValidationError(ServiceError):
    """Raised when a domain invariant or business rule is violated."""


class ConflictError(ServiceError):
    """Raised on uniqueness or state conflicts (e.g. duplicate report number)."""
