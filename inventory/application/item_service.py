from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, Optional
from uuid import UUID

from inventory.domain.entities import InventoryItem
from inventory.domain.repositories import InventoryItemRepository


@dataclass
class SyncItemResult:
    item: InventoryItem
    created: bool
    action: str = "created"
    reason: Optional[str] = None
    warehouses_initialised: int = 0


class ItemSyncUseCase:

    def init(self, repository: InventoryItemRepository) -> None:
        self.repository = repository

    def execute(self, data: Dict[str, Any]) -> SyncItemResult:
        foundation_id = UUID(str(data["foundation_id"])) if isinstance(data["foundation_id"], str) else data["foundation_id"]
        company_id = UUID(str(data["company_id"])) if isinstance(data["company_id"], str) else data["company_id"]

        existing_item = self.repository.get_by_foundation_id(foundation_id)

        if existing_item:
            existing_item.item_code = data.get("item_code", existing_item.item_code)
            existing_item.item_name = data.get("name", data.get("item_name", existing_item.item_name))
            existing_item.description = data.get("description", existing_item.description)
            existing_item.uom = data.get("unit", data.get("uom", existing_item.uom))
            existing_item.is_active = data.get("is_active", existing_item.is_active)

            saved_item = self.repository.save(existing_item)
            return SyncItemResult(
                item=saved_item,
                created=False,
                action="updated",
                reason="Item updated successfully",
                warehouses_initialised=0,
            )

        new_item = InventoryItem(
            id=data.get("id"),
            company_id=company_id,
            foundation_id=foundation_id,
            item_code=data["item_code"],
            item_name=data.get("name", data.get("item_name", "")),
            description=data.get("description"),
            uom=data.get("unit", data.get("uom", "PCS")),
            total_qty_on_hand=Decimal(str(data.get("total_qty_on_hand", "0"))),
            total_qty_reserved=Decimal(str(data.get("total_qty_reserved", "0"))),
            total_stock_value=Decimal(str(data.get("total_stock_value", "0"))),
            current_avg_cost=Decimal(str(data.get("current_avg_cost", "0"))),
            is_active=data.get("is_active", True),
        )

        saved_item = self.repository.save(new_item)
        return SyncItemResult(
            item=saved_item,
            created=True,
            action="created",
            reason="Item created successfully",
            warehouses_initialised=1,
        )