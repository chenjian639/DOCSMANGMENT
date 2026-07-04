from pydantic import BaseModel
from typing import Generic, TypeVar, Optional

T = TypeVar("T")


class PaginationMeta(BaseModel):
    total: int
    page: int
    page_size: int
    next_cursor: Optional[str] = None


class ResponseWrapper(BaseModel, Generic[T]):
    data: T
    meta: Optional[PaginationMeta] = None


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Optional[list] = None


class ErrorResponse(BaseModel):
    error: ErrorDetail
