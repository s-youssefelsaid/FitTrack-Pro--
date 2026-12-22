class ServiceError(Exception):
    def __init__(self, message: str = ""):
        super().__init__(message)
        self.message = message


class ValidationError(ServiceError):
    def __init__(self, errors: dict, message: str = "Please correct the highlighted fields."):
        super().__init__(message)
        self.errors = errors


class NotFoundError(ServiceError):
    pass


class ConflictError(ServiceError):
    pass


class AuthError(ServiceError):
    pass
