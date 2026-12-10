"""Inventory and order aggregation helpers."""

from __future__ import annotations

from typing import Any, Dict, List

from app.db.connection import db_session


def get_category_summary() -> List[Dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT category, COUNT(*) AS sku_count, SUM(in_stock) AS total_units
            FROM catalog_items
            WHERE active = 1
            GROUP BY category
            ORDER BY category ASC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def get_org_order_metrics(org_id: str) -> Dict[str, Any]:
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS order_count,
                COALESCE(SUM(quantity * unit_price_cents), 0) AS total_spend_cents
            FROM orders
            WHERE org_id = ?
            """,
            (org_id,),
        ).fetchone()
    return {
        "org_id": org_id,
        "order_count": row["order_count"] if row else 0,
        "total_spend_cents": row["total_spend_cents"] if row else 0,
    }
