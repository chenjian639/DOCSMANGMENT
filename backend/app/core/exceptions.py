from fastapi import HTTPException, status


class AppException(HTTPException):
    def __init__(self, code: str, message: str, status_code: int = status.HTTP_400_BAD_REQUEST, details: list = None):
        super().__init__(status_code=status_code, detail={"code": code, "message": message, "details": details})
        self.code = code


class NotFoundException(AppException):
    def __init__(self, entity: str = "资源"):
        super().__init__(code="NOT_FOUND", message=f"{entity}不存在", status_code=status.HTTP_404_NOT_FOUND)


class UnauthorizedException(AppException):
    def __init__(self, message: str = "未授权访问"):
        super().__init__(code="UNAUTHORIZED", message=message, status_code=status.HTTP_401_UNAUTHORIZED)


class ForbiddenException(AppException):
    def __init__(self, message: str = "权限不足"):
        super().__init__(code="FORBIDDEN", message=message, status_code=status.HTTP_403_FORBIDDEN)


class ValidationException(AppException):
    def __init__(self, message: str, details: list = None):
        super().__init__(code="VALIDATION_ERROR", message=message, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, details=details)


class ConflictException(AppException):
    def __init__(self, message: str):
        super().__init__(code="CONFLICT", message=message, status_code=status.HTTP_409_CONFLICT)
