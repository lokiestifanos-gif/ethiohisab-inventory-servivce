from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict
from uuid import UUID

from inventory.domain.entities import InventoryItem, StockTransfer
from inventory.domain.repositories import InventoryItemRepository, TransferRepository


@dataclass
class ProcessTransferResult:
    item: InventoryItem
    transfer: StockTransfer


class ProcessTransferUseCase:

    def __init__(
        self,
        item_repository: InventoryItemRepository,
        transfer_repository: TransferRepository,
    ) -> None:
        self.item_repository = item_repository
        self.transfer_repository = transfer_repository

    def execute(self, data: Dict[str, Any]) -> ProcessTransferResult:
        company_id = UUID(str(data["company_id"]))
        foundation_txn_id = UUID(str(data["foundation_txn_id"]))
        from_warehouse_id = UUID(str(data["from_warehouse_id"]))
        to_warehouse_id = UUID(str(data["to_warehouse_id"]))

        # 1. Fetch Item
        item = None
        if "item_id" in data and data["item_id"]:
            item = self.item_repository.get_by_id(UUID(str(data["item_id"])))
        elif "item_code" in data and data["item_code"]:
            item = self.item_repository.get_by_item_code(company_id, data["item_code"])

        if not item:
            raise ValueError("Target inventory item not found.")

        qty = Decimal(str(data["quantity"]))

        if item.available_qty < qty:
            raise ValueError(
                f"Cannot transfer {qty} units. Only {item.available_qty} units available."
            )

        # 2. Build Transfer Entity
        transfer = StockTransfer(
            id=None,
            company_id=company_id,
            item_id=item.id,  # type: ignore
            from_warehouse_id=from_warehouse_id,
            to_warehouse_id=to_warehouse_id,
            quantity=qty,
            foundation_txn_id=foundation_txn_id,
        )

        # 3. Save via Repositories
        saved_item = self.item_repository.save(item)
        saved_transfer = self.transfer_repository.save(transfer)

        return ProcessTransferResult(item=saved_item, transfer=saved_transfer)