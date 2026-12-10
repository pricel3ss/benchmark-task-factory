"""Request and response schemas for MedSupply."""

from __future__ import annotations

from typing import Any, List, Optional
from pydantic import BaseModel


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    token: str
    org_id: str
    role: str
    email: str


class CatalogItemOut(BaseModel):
    sku: Any
    name: Any
    category: Any
    manufacturer: Any
    unit_price_cents: Any
    in_stock: Any


class CatalogSearchResponse(BaseModel):
    query: str
    count: int
    items: List[CatalogItemOut]


class OrderOut(BaseModel):
    id: Any
    order_number: Any
    org_id: Any
    sku: Any
    item_name: Any
    status: Any
    quantity: Any
    unit_price_cents: Any
    po_reference: Any
    created_at: Any


class OrderFilterResponse(BaseModel):
    count: int
    org_scope: Optional[str] = None
    orders: List[OrderOut]
