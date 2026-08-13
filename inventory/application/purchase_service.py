from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict
from uuid import UUID

from inventory.domain.entities import InventoryItem, InventoryLot
from inventory.domain.repositories import InventoryItemRepository, InventoryLotRepository


@dataclass
class ProcessPurchaseResult:
    lot: InventoryLot
    item: InventoryItem


class ProcessPurchaseUseCase:

    def init(
        self,
        item_repository: InventoryItemRepository,
        lot_repository: InventoryLotRepository,
    ) -> None:
        self.item_repository = item_repository
        self.lot_repository = lot_repository

    def execute(self, data: Dict[str, Any]) -> ProcessPurchaseResult:
        company_id = UUID(str(data["company_id"]))
        foundation_txn_id = UUID(str(data["foundation_txn_id"]))

        # 1. Fetch item by ID or Item Code
        item = None
        if "item_id" in data and data["item_id"]:
            item = self.item_repository.get_by_id(UUID(str(data["item_id"])))
        elif "item_code" in data and data["item_code"]:
            item = self.item_repository.get_by_item_code(company_id, data["item_code"])

        if not item:
            raise ValueError("Target inventory item not found.")

        # 2. Extract purchase quantities & costs
        qty = Decimal(str(data["quantity"]))
        unit_cost = Decimal(str(data["unit_cost"]))
        added_stock_value = qty * unit_cost

        # 3. Create the new Lot entity
        lot = InventoryLot(
            id=data.get("id"),
            company_id=company_id,
            item_id=item.id,  # type: ignore
            purchase_date=data["purchase_date"],
            vendor_name=data["vendor_name"],
            vendor_tin=data.get("vendor_tin", ""),
            receipt_no=data.get("receipt_no", ""),
            machine_no=data.get("machine_no"),
            original_qty=qty,
            remaining_qty=qty,
            unit_cost=unit_cost,
            status="ACTIVE",
            foundation_txn_id=foundation_txn_id,
        )

        # 4. Update Item totals & recalculated weighted average cost
        item.total_qty_on_hand += qty
        item.total_stock_value += added_stock_value

        if item.total_qty_on_hand > 0:
            item.current_avg_cost = item.total_stock_value / item.total_qty_on_hand

        # 5. Save both via repositories
        saved_lot = self.lot_repository.save(lot)
        saved_item = self.item_repository.save(item)

        return ProcessPurchaseResult(lot=saved_lot, item=saved_item)