from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from inventory.domain.entities import InventoryLot
from inventory.domain.repositories import InventoryLotRepository
from inventory.models import InventoryLot as DjangoInventoryLot


class DjangoInventoryLotRepository(InventoryLotRepository):

    def _to_entity(self, model: DjangoInventoryLot) -> InventoryLot:
        item_id_val: UUID = getattr(model, "item_id", getattr(model.item, "id"))
        return InventoryLot(
            id=model.id,
            company_id=model.company_id,
            item_id=item_id_val,
            purchase_date=model.purchase_date,
            vendor_name=model.vendor_name,
            vendor_tin=getattr(model, "vendor_tin", ""),
            receipt_no=getattr(model, "receipt_no", ""),
            machine_no=getattr(model, "machine_no", None),
            original_qty=Decimal(str(model.original_qty)),
            remaining_qty=Decimal(str(model.remaining_qty)),
            unit_cost=Decimal(str(model.unit_cost)),
            status=model.status,
            foundation_txn_id=model.foundation_txn_id,
        )

    def save(self, lot: InventoryLot) -> InventoryLot:
        defaults = {
            "company_id": lot.company_id,
            "item_id": lot.item_id,
            "purchase_date": lot.purchase_date,
            "vendor_name": lot.vendor_name,
            "original_qty": lot.original_qty,
            "remaining_qty": lot.remaining_qty,
            "unit_cost": lot.unit_cost,
            "status": lot.status,
            "foundation_txn_id": lot.foundation_txn_id,
        }

        if hasattr(DjangoInventoryLot, "vendor_tin"):
            defaults["vendor_tin"] = lot.vendor_tin
        if hasattr(DjangoInventoryLot, "receipt_no"):
            defaults["receipt_no"] = lot.receipt_no
        if hasattr(DjangoInventoryLot, "machine_no"):
            defaults["machine_no"] = lot.machine_no

        model, _ = DjangoInventoryLot.objects.update_or_create(
            foundation_txn_id=lot.foundation_txn_id,
            defaults=defaults,
        )
        return self._to_entity(model)

    def get_active_lots_fifo(self, item_id: UUID) -> List[InventoryLot]:
        lots = DjangoInventoryLot.objects.filter(
            item_id=item_id,
            remaining_qty__gt=0,
            status="ACTIVE",
        ).order_by("purchase_date", "created_at")
        
        return [self._to_entity(lot) for lot in lots]