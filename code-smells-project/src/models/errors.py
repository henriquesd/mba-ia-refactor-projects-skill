"""Erros de domínio; o middleware de erros traduz cada um em status HTTP."""


class AppError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


class ValidationError(AppError):
    pass


class BusinessRuleError(AppError):
    pass


class UnauthorizedError(AppError):
    pass


class ForbiddenError(AppError):
    pass


class NotFoundError(AppError):
    pass


class ConflictError(AppError):
    pass
