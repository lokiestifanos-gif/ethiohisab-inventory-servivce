from dataclasses import dataclass
from decimal import Decimal
from typing import Optional
from uuid import UUID


@dataclass
class InventoryItem:
    id: Optional[UUID]
    company_id: UUID
    foundation_id: UUID
    item_code: str
    item_name: str
    description: Optional[str]
    uom: str
    total_qty_on_hand: Decimal
    total_qty_reserved: Decimal
    total_stock_value: Decimal
    current_avg_cost: Decimal
    is_active: bool

    def __post_init__(self):
        if len(self.item_name.strip()) == 0:
            raise ValueError("Item name cannot be empty.")
        if self.total_qty_on_hand < 0:
            raise ValueError("Total quantity on hand cannot be negative.")
        if self.total_qty_reserved < 0:
            raise ValueError("Total quantity reserved cannot be negative.")

    @property
    def available_qty(self) -> Decimal:
        return self.total_qty_on_hand - self.total_qty_reserved


@dataclass
class InventoryLot:
    id: Optional[UUID]
    company_id: UUID
    item_id: UUID
    purchase_date: object
    vendor_name: str
    vendor_tin: str
    receipt_no: str
    machine_no: Optional[str]
    original_qty: Decimal
    remaining_qty: Decimal
    unit_cost: Decimal
    status: str
    foundation_txn_id: UUID

    def __post_init__(self):
        if self.original_qty <= 0:
            raise ValueError("Purchase quantity must be greater than zero.")
        if self.unit_cost <= 0:
            raise ValueError("Unit cost must be greater than zero.")
        if self.remaining_qty < 0:
            raise ValueError("Remaining quantity cannot be negative.")


@dataclass
class SaleReservation:
    id: Optional[UUID]
    company_id: UUID
    item_id: UUID
    reserved_qty: Decimal
    status: str  # "RESERVED", "COMMITTED", "RELEASED"
    foundation_txn_id: UUID

    def __post_init__(self):
        if self.reserved_qty <= 0:
            raise ValueError("Reserved quantity must be greater than zero.")


@dataclass
class StockAdjustment:
    id: Optional[UUID]
    company_id: UUID
    item_id: UUID
    adjustment_type: str  # "IN" or "OUT"
    quantity: Decimal
    unit_cost: Decimal
    reason: str
    foundation_txn_id: UUID

    def __post_init__(self):
        if self.quantity <= 0:
            raise ValueError("Adjustment quantity must be greater than zero.")
        if self.adjustment_type not in ["IN", "OUT"]:
            raise ValueError("Adjustment type must be either 'IN' or 'OUT'.")


@dataclass
class StockTransfer:
    id: Optional[UUID]
    company_id: UUID
    item_id: UUID
    from_warehouse_id: UUID
    to_warehouse_id: UUID
    quantity: Decimal
    foundation_txn_id: UUID

    def __post_init__(self):
        if self.quantity <= 0:
            raise ValueError("Transfer quantity must be greater than zero.")
        if self.from_warehouse_id == self.to_warehouse_id:
            raise ValueError("Source and destination warehouses cannot be the same.")