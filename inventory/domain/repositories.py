from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from .entities import (
    InventoryItem,
    InventoryLot,
    SaleReservation,
    StockAdjustment,
    StockTransfer,
)


class InventoryItemRepository(ABC):

    @abstractmethod
    def get_by_foundation_id(self, foundation_id: UUID) -> Optional[InventoryItem]:
        pass

    @abstractmethod
    def get_by_id(self, item_id: UUID) -> Optional[InventoryItem]:
        pass

    @abstractmethod
    def get_by_item_code(self, company_id: UUID, item_code: str) -> Optional[InventoryItem]:
        pass

    @abstractmethod
    def save(self, item: InventoryItem) -> InventoryItem:
        pass

    @abstractmethod
    def get_active_warehouse_count(self, company_id: UUID) -> int:
        pass


class InventoryLotRepository(ABC):

    @abstractmethod
    def save(self, lot: InventoryLot) -> InventoryLot:
        pass

    @abstractmethod
    def get_active_lots_fifo(self, item_id: UUID) -> List[InventoryLot]:
        pass


class ReservationRepository(ABC):

    @abstractmethod
    def save(self, reservation: SaleReservation) -> SaleReservation:
        pass

    @abstractmethod
    def get_by_foundation_txn_id(self, foundation_txn_id: UUID) -> Optional[SaleReservation]:
        pass


class AdjustmentRepository(ABC):

    @abstractmethod
    def save(self, adjustment: StockAdjustment) -> StockAdjustment:
        pass


class TransferRepository(ABC):

    @abstractmethod
    def save(self, transfer: StockTransfer) -> StockTransfer:
        pass