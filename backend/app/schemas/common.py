from typing import Generic, TypeVar
from pydantic import BaseModel

T = TypeVar('T')


class Pagination(BaseModel):
    page: int
    per_page: int
    total: int
    total_pages: int
    has_next: bool
    has_prev: bool


class PaginatedResponse(BaseModel, Generic[T]):
    data: list[T]
    pagination: Pagination


class MessageResponse(BaseModel):
    message: str


class ApiError(BaseModel):
    type: str
    title: str
    status: int
    detail: str
    errors: dict[str, str] | None = None
