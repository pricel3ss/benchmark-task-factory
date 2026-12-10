"""Medical supplies catalog search and browsing routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.config import DEFAULT_PAGE_LIMIT, MAX_PAGE_LIMIT
from app.db.connection import db_session
from app.models.schemas import CatalogItemOut, CatalogSearchResponse
from app.services.inventory import get_category_summary
from app.utils.query_helpers import normalize_query_param, resolve_catalog_sort

router = APIRouter(prefix="/api/catalog", tags=["catalog"])


@router.get("/categories")
def list_categories():
    return {"categories": get_category_summary()}


@router.get("/search", response_model=CatalogSearchResponse)
def search_catalog(
    q: Optional[str] = Query(default="", description="Free-text product search"),
    category: Optional[str] = Query(default=None, description="Optional category filter"),
    sort: Optional[str] = Query(default="name", description="Sort key"),
    limit: int = Query(default=DEFAULT_PAGE_LIMIT, ge=1, le=MAX_PAGE_LIMIT),
):
    term = normalize_query_param(q)
    cat = normalize_query_param(category)
    order_clause = resolve_catalog_sort(sort)

    clauses = ["active = 1"]
    if term:
        clauses.append(f"name LIKE '%{term}%'")
    if cat:
        clauses.append(f"category = '{cat}'")

    where_sql = " AND ".join(clauses)
    sql = (
        "SELECT sku, name, category, manufacturer, unit_price_cents, in_stock "
        f"FROM catalog_items WHERE {where_sql} ORDER BY {order_clause} LIMIT {int(limit)}"
    )

    with db_session() as conn:
        rows = conn.execute(sql).fetchall()

    items = [
        CatalogItemOut(
            sku=r[0],
            name=r[1],
            category=r[2],
            manufacturer=r[3],
            unit_price_cents=r[4],
            in_stock=r[5],
        )
        for r in rows
    ]
    return CatalogSearchResponse(query=term, count=len(items), items=items)


@router.get("/items/{sku}")
def get_item_by_sku(sku: str):
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT sku, name, category, manufacturer, unit_price_cents, in_stock
            FROM catalog_items
            WHERE sku = ? AND active = 1
            """,
            (sku.strip(),),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="SKU not found")
    return dict(row)
