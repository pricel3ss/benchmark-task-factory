"""Query string normalization helpers used by catalog and order routes."""

from __future__ import annotations

from urllib.parse import unquote

ALLOWED_CATALOG_SORTS = {
    "name": "name ASC",
    "price_asc": "unit_price_cents ASC",
    "price_desc": "unit_price_cents DESC",
    "stock": "in_stock DESC",
}


def normalize_query_param(raw: str | None) -> str:
    """Decode legacy double-encoded ERP bookmarks and trim surrounding whitespace."""
    if raw is None:
        return ""
    return unquote(raw).strip()


def resolve_catalog_sort(sort_key: str | None) -> str:
    if not sort_key:
        return ALLOWED_CATALOG_SORTS["name"]
    return ALLOWED_CATALOG_SORTS.get(sort_key.strip().lower(), ALLOWED_CATALOG_SORTS["name"])
