from fastapi import HTTPException, status


class RemitBridgeError(Exception):
    """Base application error."""
    def __init__(self, message: str, code: str = "ERROR") -> None:
        self.message = message
        self.code = code
        super().__init__(message)


class NotFoundError(RemitBridgeError):
    def __init__(self, resource: str, id: str | int) -> None:
        super().__init__(f"{resource} '{id}' not found", "NOT_FOUND")


class ConflictError(RemitBridgeError):
    def __init__(self, message: str) -> None:
        super().__init__(message, "CONFLICT")


class PermissionError(RemitBridgeError):
    def __init__(self, message: str = "Permission denied") -> None:
        super().__init__(message, "FORBIDDEN")


class ValidationError(RemitBridgeError):
    def __init__(self, message: str) -> None:
        super().__init__(message, "VALIDATION_ERROR")


class StellarError(RemitBridgeError):
    def __init__(self, message: str) -> None:
        super().__init__(message, "STELLAR_ERROR")


class PaymentError(RemitBridgeError):
    def __init__(self, message: str) -> None:
        super().__init__(message, "PAYMENT_ERROR")


def to_http_exception(error: RemitBridgeError) -> HTTPException:
    status_map = {
        "NOT_FOUND": status.HTTP_404_NOT_FOUND,
        "CONFLICT": status.HTTP_409_CONFLICT,
        "FORBIDDEN": status.HTTP_403_FORBIDDEN,
        "VALIDATION_ERROR": status.HTTP_422_UNPROCESSABLE_ENTITY,
    }
    return HTTPException(
        status_code=status_map.get(error.code, status.HTTP_500_INTERNAL_SERVER_ERROR),
        detail={"code": error.code, "message": error.message},
    )
