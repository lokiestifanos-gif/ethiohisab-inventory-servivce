from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Dict
from uuid import UUID

from inventory.domain.entities import InventoryItem, InventoryLot, StockAdjustment
from inventory.domain.repositories import (
    AdjustmentRepository,
    InventoryItemRepository,
    InventoryLotRepository,
)


@dataclass
class ProcessAdjustmentResult:
    item: InventoryItem
    adjustment: StockAdjustment


class ProcessAdjustmentUseCase:

    def init(
        self,
        item_repository: InventoryItemRepository,
        lot_repository: InventoryLotRepository,
        adjustment_repository: AdjustmentRepository,
    ) -> None:
        self.item_repository = item_repository
        self.lot_repository = lot_repository
        self.adjustment_repository = adjustment_repository

    def execute(self, data: Dict[str, Any]) -> ProcessAdjustmentResult:
        company_id = UUID(str(data["company_id"]))
        foundation_txn_id = UUID(str(data["foundation_txn_id"]))
        adj_type = str(data["adjustment_type"]).upper()  # "IN" or "OUT"

        # 1. Fetch Item
        item = None
        if "item_id" in data and data["item_id"]:
            item = self.item_repository.get_by_id(UUID(str(data["item_id"])))
        elif "item_code" in data and data["item_code"]:
            item = self.item_repository.get_by_item_code(company_id, data["item_code"])

        if not item:
            raise ValueError("Target inventory item not found.")

        qty = Decimal(str(data["quantity"]))
        unit_cost = Decimal(str(data.get("unit_cost", item.current_avg_cost)))
        reason = str(data.get("reason", "Stock Adjustment"))

        # 2. Handle Adjustment Logic
        if adj_type == "IN":
            added_value = qty * unit_cost
            item.total_qty_on_hand += qty
            item.total_stock_value += added_value

            if item.total_qty_on_hand > 0:
                item.current_avg_cost = item.total_stock_value / item.total_qty_on_hand

            # Create an active lot for incoming stock
            lot = InventoryLot(
                id=None,
                company_id=company_id,
                item_id=item.id,  # type: ignore
                purchase_date=date.today(),
                vendor_name="Stock Adjustment (IN)",
                vendor_tin="",
                receipt_no="",
                machine_no=None,
                original_qty=qty,
                remaining_qty=qty,
                unit_cost=unit_cost,
                status="ACTIVE",
                foundation_txn_id=foundation_txn_id,
            )
            self.lot_repository.save(lot)

        elif adj_type == "OUT":
            if item.total_qty_on_hand < qty:
                raise ValueError(
                    f"Cannot adjust out {qty} units. Only {item.total_qty_on_hand} available on hand."
                )

            # FIFO Deduction
            active_lots = self.lot_repository.get_active_lots_fifo(item.id)  # type: ignore
            remaining_to_deduct = qty

            for lot in active_lots:
                if remaining_to_deduct <= 0:
                    break

                deduct_from_lot = min(lot.remaining_qty, remaining_to_deduct)
                lot.remaining_qty -= deduct_from_lot
                remaining_to_deduct -= deduct_from_lot

                if lot.remaining_qty == 0:
                    lot.status = "EXHAUSTED"

                self.lot_repository.save(lot)

            deducted_value = qty * item.current_avg_cost
            item.total_qty_on_hand -= qty
            item.total_stock_value = max(Decimal("0"), item.total_stock_value - deducted_value)

            if item.total_qty_on_hand > 0:
                item.current_avg_cost = item.total_stock_value / item.total_qty_on_hand
            else:
                item.current_avg_cost = Decimal("0")

        else:
            raise ValueError("Adjustment type must be either 'IN' or 'OUT'.")
        # 3. Save Adjustment Audit Record & Item
        adjustment = StockAdjustment(
            id=None,
            company_id=company_id,
            item_id=item.id,  # type: ignore
            adjustment_type=adj_type,
            quantity=qty,
            unit_cost=unit_cost,
            reason=reason,
            foundation_txn_id=foundation_txn_id,
        )

        saved_item = self.item_repository.save(item)
        saved_adj = self.adjustment_repository.save(adjustment)

        return ProcessAdjustmentResult(item=saved_item, adjustment=saved_adj)