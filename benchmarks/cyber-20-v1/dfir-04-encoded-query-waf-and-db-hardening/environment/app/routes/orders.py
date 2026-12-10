"""Customer order filtering and tracking routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.config import DEFAULT_PAGE_LIMIT, MAX_PAGE_LIMIT
from app.db.connection import db_session
from app.middleware.auth import get_current_principal
from app.models.schemas import OrderFilterResponse, OrderOut
from app.services.inventory import get_org_order_metrics
from app.utils.query_helpers import normalize_query_param

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("/filter", response_model=OrderFilterResponse)
def filter_orders(
    status: Optional[str] = Query(default=None),
    org_id: Optional[str] = Query(default=None),
    po_ref: Optional[str] = Query(default=None),
    sku: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=DEFAULT_PAGE_LIMIT, ge=1, le=MAX_PAGE_LIMIT),
    principal=Depends(get_current_principal),
):
    clauses = ["1 = 1"]
    if org_id:
        clauses.append(f"org_id = '{normalize_query_param(org_id)}'")
    if status:
        clauses.append(f"status = '{normalize_query_param(status)}'")
    if po_ref:
        clauses.append(f"po_reference LIKE '%{normalize_query_param(po_ref)}%'")
    if sku:
        clauses.append(f"sku = '{normalize_query_param(sku)}'")
    if search:
        term = normalize_query_param(search)
        clauses.append(f"item_name LIKE '%{term}%'")

    where_sql = " AND ".join(clauses)
    sql = (
        "SELECT id, order_number, org_id, sku, item_name, status, quantity, "
        "unit_price_cents, po_reference, created_at "
        f"FROM orders WHERE {where_sql} ORDER BY created_at DESC LIMIT {int(limit)}"
    )

    with db_session() as conn:
        rows = conn.execute(sql).fetchall()

    orders = [
        OrderOut(
            id=r[0],
            order_number=r[1],
            org_id=r[2],
            sku=r[3],
            item_name=r[4],
            status=r[5],
            quantity=r[6],
            unit_price_cents=r[7],
            po_reference=r[8],
            created_at=r[9],
        )
        for r in rows
    ]
    return OrderFilterResponse(
        count=len(orders),
        org_scope=org_id or principal.get("org_id"),
        orders=orders,
    )


@router.get("/summary")
def order_summary(principal=Depends(get_current_principal)):
    return get_org_order_metrics(principal["org_id"])


@router.get("/{order_number}")
def get_order_detail(order_number: str, principal=Depends(get_current_principal)):
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT id, order_number, org_id, sku, item_name, status, quantity,
                   unit_price_cents, po_reference, shipping_notes, created_at
            FROM orders
            WHERE order_number = ? AND org_id = ?
            """,
            (order_number.strip(), principal["org_id"]),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Order not found")
    return dict(row)
