from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from inventory.domain.entities import StockAdjustment
from inventory.domain.repositories import AdjustmentRepository
import inventory.models as django_models


class DjangoAdjustmentRepository(AdjustmentRepository):

    def _get_model_class(self) -> Any:
        for model_name in ["StockAdjustment", "InventoryAdjustment", "Adjustment"]:
            model_cls = getattr(django_models, model_name, None)
            if model_cls is not None:
                return model_cls
        raise AttributeError("No Adjustment model found in inventory.models")

    def _to_entity(self, model: Any) -> StockAdjustment:
        item_id_val: UUID = getattr(model, "item_id", getattr(model.item, "id"))
        return StockAdjustment(
            id=model.id,
            company_id=model.company_id,
            item_id=item_id_val,
            adjustment_type=getattr(model, "adjustment_type", getattr(model, "type", "IN")),
            quantity=Decimal(str(getattr(model, "quantity", getattr(model, "qty", "0")))),
            unit_cost=Decimal(str(getattr(model, "unit_cost", getattr(model, "cost", "0")))),
            reason=getattr(model, "reason", ""),
            foundation_txn_id=model.foundation_txn_id,
        )

    def save(self, adjustment: StockAdjustment) -> StockAdjustment:
        ModelClass = self._get_model_class()

        defaults = {
            "company_id": adjustment.company_id,
            "item_id": adjustment.item_id,
            "quantity": adjustment.quantity,
            "unit_cost": adjustment.unit_cost,
            "foundation_txn_id": adjustment.foundation_txn_id,
        }

        if hasattr(ModelClass, "adjustment_type"):
            defaults["adjustment_type"] = adjustment.adjustment_type
        elif hasattr(ModelClass, "type"):
            defaults["type"] = adjustment.adjustment_type

        if hasattr(ModelClass, "reason"):
            defaults["reason"] = adjustment.reason

        model, _ = ModelClass.objects.update_or_create(
            foundation_txn_id=adjustment.foundation_txn_id,
            defaults=defaults,
        )
        return self._to_entity(model)