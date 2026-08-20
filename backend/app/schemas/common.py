"""Shared response envelope and pagination primitives used by every router.

Every successful response body is either `{"data": ...}` or
`{"data": [...], "meta": {...pagination...}}`; every error response is shaped
by `app.core.exceptions` instead. Keeping this in one place means the frontend
never has to special-case a single endpoint's response shape.
"""

from __future__ import annotations

import math
from typing import Generic, Literal, TypeVar

from fastapi import Query
from pydantic import BaseModel, Field

T = TypeVar("T")


class DataResponse(BaseModel, Generic[T]):
    data: T


class PageMeta(BaseModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int


class PaginatedResponse(BaseModel, Generic[T]):
    data: list[T]
    meta: PageMeta

    @classmethod
    def build(cls, items: list[T], *, page: int, page_size: int, total_items: int) -> PaginatedResponse[T]:
        total_pages = math.ceil(total_items / page_size) if page_size else 0
        return cls(
            data=items,
            meta=PageMeta(page=page, page_size=page_size, total_items=total_items, total_pages=total_pages),
        )


class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    search: str | None = None
    sort_by: str | None = None
    sort_order: Literal["asc", "desc"] = "desc"

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


def pagination_params(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    sort_by: str | None = Query(default=None),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
) -> PaginationParams:
    return PaginationParams(page=page, page_size=page_size, search=search, sort_by=sort_by, sort_order=sort_order)
