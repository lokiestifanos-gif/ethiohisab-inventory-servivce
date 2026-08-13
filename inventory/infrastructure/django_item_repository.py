from decimal import Decimal
from typing import Optional
from uuid import UUID

from inventory.domain.entities import InventoryItem
from inventory.domain.repositories import InventoryItemRepository
from inventory.models import InventoryItem as DjangoInventoryItem


class DjangoInventoryItemRepository(InventoryItemRepository):

    def _to_entity(self, model: DjangoInventoryItem) -> InventoryItem:
        return InventoryItem(
            id=model.id,
            company_id=model.company_id,
            foundation_id=model.foundation_id,
            item_code=model.item_code,
            item_name=model.name,
            description=getattr(model, "description", None),
            uom=model.unit,
            total_qty_on_hand=Decimal(str(model.total_qty_on_hand)),
            total_qty_reserved=Decimal(str(model.total_qty_reserved)),
            total_stock_value=Decimal(str(model.total_stock_value)),
            current_avg_cost=Decimal(str(model.current_avg_cost)),
            is_active=model.is_active,
        )

    def get_by_foundation_id(self, foundation_id: UUID) -> Optional[InventoryItem]:
        try:
            model = DjangoInventoryItem.objects.get(foundation_id=foundation_id)
            return self._to_entity(model)
        except DjangoInventoryItem.DoesNotExist:
            return None

    def get_by_id(self, item_id: UUID) -> Optional[InventoryItem]:
        try:
            model = DjangoInventoryItem.objects.get(id=item_id)
            return self._to_entity(model)
        except DjangoInventoryItem.DoesNotExist:
            return None

    def get_by_item_code(self, company_id: UUID, item_code: str) -> Optional[InventoryItem]:
        try:
            model = DjangoInventoryItem.objects.get(company_id=company_id, item_code=item_code)
            return self._to_entity(model)
        except DjangoInventoryItem.DoesNotExist:
            return None

    def save(self, item: InventoryItem) -> InventoryItem:
        defaults = {
            "company_id": item.company_id,
            "item_code": item.item_code,
            "name": item.item_name,
            "unit": item.uom,
            "total_qty_on_hand": item.total_qty_on_hand,
            "total_qty_reserved": item.total_qty_reserved,
            "total_stock_value": item.total_stock_value,
            "current_avg_cost": item.current_avg_cost,
            "is_active": item.is_active,
        }
        
        # Only set description if model field actually exists
        if hasattr(DjangoInventoryItem, "description"):
            defaults["description"] = item.description

        model, _ = DjangoInventoryItem.objects.update_or_create(
            foundation_id=item.foundation_id,
            defaults=defaults,
        )
        return self._to_entity(model)

    def get_active_warehouse_count(self, company_id: UUID) -> int:
        return 1