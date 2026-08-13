from decimal import Decimal
from typing import Optional
from uuid import UUID

from inventory.domain.entities import SaleReservation
from inventory.domain.repositories import ReservationRepository
from inventory.models import SaleReservation as DjangoSaleReservation


class DjangoReservationRepository(ReservationRepository):

    def _to_entity(self, model: DjangoSaleReservation) -> SaleReservation:
        item_id_val: UUID = getattr(model, "item_id", getattr(model.item, "id"))
        return SaleReservation(
            id=model.id,
            company_id=model.company_id,
            item_id=item_id_val,
            reserved_qty=Decimal(str(getattr(model, "reserved_qty", getattr(model, "quantity", "0")))),
            status=model.status,
            foundation_txn_id=model.foundation_txn_id,
        )

    def save(self, reservation: SaleReservation) -> SaleReservation:
        defaults = {
            "company_id": reservation.company_id,
            "item_id": reservation.item_id,
            "status": reservation.status,
            "foundation_txn_id": reservation.foundation_txn_id,
        }

        if hasattr(DjangoSaleReservation, "reserved_qty"):
            defaults["reserved_qty"] = reservation.reserved_qty
        elif hasattr(DjangoSaleReservation, "quantity"):
            defaults["quantity"] = reservation.reserved_qty

        model, _ = DjangoSaleReservation.objects.update_or_create(
            foundation_txn_id=reservation.foundation_txn_id,
            defaults=defaults,
        )
        return self._to_entity(model)

    def get_by_foundation_txn_id(self, foundation_txn_id: UUID) -> Optional[SaleReservation]:
        try:
            model = DjangoSaleReservation.objects.get(foundation_txn_id=foundation_txn_id)
            return self._to_entity(model)
        except DjangoSaleReservation.DoesNotExist:
            return None