from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict
from uuid import UUID

from inventory.domain.entities import InventoryItem, SaleReservation
from inventory.domain.repositories import (
    InventoryItemRepository,
    InventoryLotRepository,
    ReservationRepository,
)


@dataclass
class ProcessSaleResult:
    item: InventoryItem
    reservation: SaleReservation
    action: str


class ProcessSaleUseCase:

    def init(
        self,
        item_repository: InventoryItemRepository,
        lot_repository: InventoryLotRepository,
        reservation_repository: ReservationRepository,
    ) -> None:
        self.item_repository = item_repository
        self.lot_repository = lot_repository
        self.reservation_repository = reservation_repository

    def execute(self, data: Dict[str, Any]) -> ProcessSaleResult:
        company_id = UUID(str(data["company_id"]))
        foundation_txn_id = UUID(str(data["foundation_txn_id"]))
        action = str(data["action"]).upper()  # RESERVE, RELEASE, or COMMIT

        # 1. Fetch Item
        item = None
        if "item_id" in data and data["item_id"]:
            item = self.item_repository.get_by_id(UUID(str(data["item_id"])))
        elif "item_code" in data and data["item_code"]:
            item = self.item_repository.get_by_item_code(company_id, data["item_code"])

        if not item:
            raise ValueError("Target inventory item not found.")

        qty = Decimal(str(data.get("quantity", "0")))

        # -------------------------------------------------------------
        # ACTION 1: RESERVE
        # -------------------------------------------------------------
        if action == "RESERVE":
            if item.available_qty < qty:
                raise ValueError(
                    f"Insufficient available stock. Required: {qty}, Available: {item.available_qty}"
                )

            item.total_qty_reserved += qty

            reservation = SaleReservation(
                id=None,
                company_id=company_id,
                item_id=item.id,  # type: ignore
                reserved_qty=qty,
                status="RESERVED",
                foundation_txn_id=foundation_txn_id,
            )

            saved_item = self.item_repository.save(item)
            saved_reservation = self.reservation_repository.save(reservation)
            return ProcessSaleResult(item=saved_item, reservation=saved_reservation, action="RESERVED")

        # -------------------------------------------------------------
        # ACTION 2: RELEASE
        # -------------------------------------------------------------
        elif action == "RELEASE":
            reservation = self.reservation_repository.get_by_foundation_txn_id(foundation_txn_id)
            if not reservation:
                raise ValueError(f"No existing reservation found for transaction {foundation_txn_id}")

            if reservation.status != "RESERVED":
                raise ValueError(f"Reservation is already {reservation.status} and cannot be released.")

            item.total_qty_reserved = max(Decimal("0"), item.total_qty_reserved - reservation.reserved_qty)
            reservation.status = "RELEASED"

            saved_item = self.item_repository.save(item)
            saved_reservation = self.reservation_repository.save(reservation)
            return ProcessSaleResult(item=saved_item, reservation=saved_reservation, action="RELEASED")

        # -------------------------------------------------------------
        # ACTION 3: COMMIT (FIFO Deduction)
        # -------------------------------------------------------------
        elif action == "COMMIT":
            reservation = self.reservation_repository.get_by_foundation_txn_id(foundation_txn_id)
            
            # If not reserved prior, validate on-hand availability
            commit_qty = reservation.reserved_qty if reservation else qty
            if commit_qty <= 0:
                raise ValueError("Commit quantity must be greater than zero.")
            if item.total_qty_on_hand < commit_qty:
                raise ValueError(
                    f"Insufficient stock on hand to commit sale. Required: {commit_qty}, On Hand: {item.total_qty_on_hand}"
                )

            # FIFO Lot deduction
            active_lots = self.lot_repository.get_active_lots_fifo(item.id)  # type: ignore
            remaining_to_deduct = commit_qty

            for lot in active_lots:
                if remaining_to_deduct <= 0:
                    break

                deduct_from_lot = min(lot.remaining_qty, remaining_to_deduct)
                lot.remaining_qty -= deduct_from_lot
                remaining_to_deduct -= deduct_from_lot

                if lot.remaining_qty == 0:
                    lot.status = "EXHAUSTED"

                self.lot_repository.save(lot)

            # Update item totals
            deducted_value = commit_qty * item.current_avg_cost
            item.total_qty_on_hand -= commit_qty
            item.total_stock_value = max(Decimal("0"), item.total_stock_value - deducted_value)

            if reservation:
                item.total_qty_reserved = max(Decimal("0"), item.total_qty_reserved - reservation.reserved_qty)
                reservation.status = "COMMITTED"
                saved_reservation = self.reservation_repository.save(reservation)
            else:
                saved_reservation = SaleReservation(
                    id=None,
                    company_id=company_id,
                    item_id=item.id,  # type: ignore
                    reserved_qty=commit_qty,
                    status="COMMITTED",
                    foundation_txn_id=foundation_txn_id,
                )
                saved_reservation = self.reservation_repository.save(saved_reservation)

            if item.total_qty_on_hand > 0:
                item.current_avg_cost = item.total_stock_value / item.total_qty_on_hand
            else:
                item.current_avg_cost = Decimal("0")

            saved_item = self.item_repository.save(item)
            return ProcessSaleResult(item=saved_item, reservation=saved_reservation, action="COMMITTED")

        else:
            raise ValueError(f"Invalid action '{action}'. Expected RESERVE, RELEASE, or COMMIT.")