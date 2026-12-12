from typing import Optional


class AppError(Exception):
    def __init__(
        self,
        message: str,
        status_code: int = 500,
        code: str = "INTERNAL_ERROR",
        upstream_error: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.upstream_error = upstream_error


class MyDocConfigError(AppError):
    def __init__(self, message: str = "Токен MyDoc API не настроен на сервере.") -> None:
        super().__init__(message=message, status_code=503, code="MYDOC_NOT_CONFIGURED")


class MyDocAuthError(AppError):
    def __init__(self, message: str = "Ошибка авторизации в MyDoc API.", status_code: int = 401) -> None:
        super().__init__(message=message, status_code=status_code, code="MYDOC_AUTH_ERROR")


class MyDocForbiddenError(AppError):
    def __init__(self, message: str = "Нет доступа к выбранному филиалу или ресурсу MyDoc.") -> None:
        super().__init__(message=message, status_code=403, code="MYDOC_FORBIDDEN")


class MyDocNotFoundError(AppError):
    def __init__(self, message: str = "Данные не найдены в MyDoc.") -> None:
        super().__init__(message=message, status_code=404, code="MYDOC_NOT_FOUND")


class MyDocRateLimitError(AppError):
    def __init__(self, message: str = "Превышен лимит запросов к MyDoc API. Повторите через пару секунд.") -> None:
        super().__init__(message=message, status_code=429, code="MYDOC_RATE_LIMITED")


class MyDocBusinessError(AppError):
    def __init__(self, message: str, code: str = "MYDOC_BUSINESS_ERROR", status_code: int = 422) -> None:
        super().__init__(message=message, status_code=status_code, code=code, upstream_error=message)


class MyDocUpstreamError(AppError):
    def __init__(self, message: str = "Сервер MyDoc временно недоступен. Попробуйте позже.") -> None:
        super().__init__(message=message, status_code=502, code="MYDOC_UPSTREAM_ERROR")
