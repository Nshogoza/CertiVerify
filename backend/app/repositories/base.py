"""Generic pagination helper shared by every repository's `list_*` method.

Kept as a plain function (not a base-repository class) since each repository's
searchable/sortable columns differ — the caller supplies which columns
`search` should match against and a whitelist of columns `sort_by` may
reference (never taking `sort_by` directly as a column name, to avoid an
injection vector via `getattr`).
"""

from __future__ import annotations

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.common import PaginationParams


async def paginate(
    db: AsyncSession,
    stmt: Select,
    params: PaginationParams,
    *,
    search_columns: list | None = None,
    sortable_columns: dict[str, object] | None = None,
    default_sort_column: object | None = None,
) -> tuple[list, int]:
    if params.search and search_columns:
        pattern = f"%{params.search}%"
        stmt = stmt.where(or_(*[col.ilike(pattern) for col in search_columns]))

    # Counting via `stmt.with_only_columns(func.count())` is a trap: with
    # SQLAlchemy 2.0's `maintain_column_froms` defaulting to False, it silently
    # drops the FROM clause, so `SELECT count(*)` runs with no table at all and
    # always returns 1 — never an error, just wrong. Wrapping the (filtered,
    # not-yet-paginated) statement as a subquery counts the real row set.
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total_items = (await db.execute(count_stmt)).scalar_one()

    if params.sort_by and sortable_columns and params.sort_by in sortable_columns:
        column = sortable_columns[params.sort_by]
        stmt = stmt.order_by(column.desc() if params.sort_order == "desc" else column.asc())
    elif default_sort_column is not None:
        stmt = stmt.order_by(default_sort_column.desc())

    stmt = stmt.offset(params.offset).limit(params.page_size)
    items = (await db.execute(stmt)).scalars().all()

    return list(items), total_items
