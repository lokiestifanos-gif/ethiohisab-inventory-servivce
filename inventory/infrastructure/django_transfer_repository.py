from decimal import Decimal
from typing import Any
from uuid import UUID

from inventory.domain.entities import StockTransfer
from inventory.domain.repositories import TransferRepository
import inventory.models as django_models


class DjangoTransferRepository(TransferRepository):

    def _get_model_class(self) -> Any:
        for model_name in ["StockTransfer", "InventoryTransfer", "Transfer"]:
            model_cls = getattr(django_models, model_name, None)
            if model_cls is not None:
                return model_cls
        raise AttributeError("No Transfer model found in inventory.models")

    def _to_entity(self, model: Any) -> StockTransfer:
        item_id_val: UUID = getattr(model, "item_id", getattr(model.item, "id"))
        return StockTransfer(
            id=model.id,
            company_id=model.company_id,
            item_id=item_id_val,
            from_warehouse_id=model.from_warehouse_id,
            to_warehouse_id=model.to_warehouse_id,
            quantity=Decimal(str(getattr(model, "quantity", getattr(model, "qty", "0")))),
            foundation_txn_id=model.foundation_txn_id,
        )

    def save(self, transfer: StockTransfer) -> StockTransfer:
        ModelClass = self._get_model_class()

        defaults = {
            "company_id": transfer.company_id,
            "item_id": transfer.item_id,
            "from_warehouse_id": transfer.from_warehouse_id,
            "to_warehouse_id": transfer.to_warehouse_id,
            "quantity": transfer.quantity,
            "foundation_txn_id": transfer.foundation_txn_id,
        }

        model, _ = ModelClass.objects.update_or_create(
            foundation_txn_id=transfer.foundation_txn_id,
            defaults=defaults,
        )
        return self._to_entity(model)