from typing import Any, Dict, cast
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ..application.adjustment_service import ProcessAdjustmentUseCase
from ..application.item_service import ItemSyncUseCase
from ..application.purchase_service import ProcessPurchaseUseCase
from ..application.sale_service import ProcessSaleUseCase
from ..application.transfer_service import ProcessTransferUseCase
from ..infrastructure.django_adjustment_repository import DjangoAdjustmentRepository
from ..infrastructure.django_item_repository import DjangoInventoryItemRepository
from ..infrastructure.django_lot_repository import DjangoInventoryLotRepository
from ..infrastructure.django_reservation_repository import DjangoReservationRepository
from ..infrastructure.django_transfer_repository import DjangoTransferRepository
from .serializers import (
    ItemSyncSerializer,
    ProcessAdjustmentSerializer,
    ProcessPurchaseSerializer,
    ProcessSaleSerializer,
    ProcessTransferSerializer,
)

class ItemSyncView(APIView):

    def post(self, request, *args, **kwargs):
        serializer = ItemSyncSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = cast(Dict[str, Any], serializer.validated_data)

        repository = DjangoInventoryItemRepository()
        use_case = ItemSyncUseCase(repository)

        result = use_case.execute(data)

        response_data = {
            "status": "success",
            "action": result.action,
            "reason": result.reason,
            "item_id": str(result.item.id) if result.item.id else None,
            "foundation_id": str(result.item.foundation_id),
            "item_code": result.item.item_code,
            "warehouses_initialised": result.warehouses_initialised,
        }

        http_status = status.HTTP_201_CREATED if result.created else status.HTTP_200_OK
        return Response(response_data, status=http_status)


class ProcessPurchaseView(APIView):

    def post(self, request, *args, **kwargs):
        serializer = ProcessPurchaseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = cast(Dict[str, Any], serializer.validated_data)

        item_repo = DjangoInventoryItemRepository()
        lot_repo = DjangoInventoryLotRepository()

        use_case = ProcessPurchaseUseCase(item_repo, lot_repo)

        try:
            result = use_case.execute(data)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        response_data = {
            "status": "success",
            "message": "Purchase processed successfully.",
            "lot_id": str(result.lot.id) if result.lot.id else None,
            "item_id": str(result.item.id) if result.item.id else None,
            "total_qty_on_hand": str(result.item.total_qty_on_hand),
            "total_stock_value": str(result.item.total_stock_value),
            "current_avg_cost": str(result.item.current_avg_cost),
        }

        return Response(response_data, status=status.HTTP_201_CREATED)


class ProcessSaleView(APIView):

    def post(self, request, *args, **kwargs):
        serializer = ProcessSaleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = cast(Dict[str, Any], serializer.validated_data)

        item_repo = DjangoInventoryItemRepository()
        lot_repo = DjangoInventoryLotRepository()
        res_repo = DjangoReservationRepository()

        use_case = ProcessSaleUseCase(item_repo, lot_repo, res_repo)

        try:
            result = use_case.execute(data)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        response_data = {
            "status": "success",
            "action": result.action,
            "reservation_id": str(result.reservation.id) if result.reservation.id else None,
            "item_id": str(result.item.id) if result.item.id else None,
            "total_qty_on_hand": str(result.item.total_qty_on_hand),
            "total_qty_reserved": str(result.item.total_qty_reserved),
            "available_qty": str(result.item.available_qty),
        }

        return Response(response_data, status=status.HTTP_200_OK)


class ProcessAdjustmentView(APIView):

    def post(self, request, *args, **kwargs):
        serializer = ProcessAdjustmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = cast(Dict[str, Any], serializer.validated_data)

        item_repo = DjangoInventoryItemRepository()
        lot_repo = DjangoInventoryLotRepository()
        adj_repo = DjangoAdjustmentRepository()

        use_case = ProcessAdjustmentUseCase(item_repo, lot_repo, adj_repo)

        try:
            result = use_case.execute(data)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        response_data = {
            "status": "success",
            "message": "Stock adjustment processed successfully.",
            "adjustment_id": str(result.adjustment.id) if result.adjustment.id else None,
            "item_id": str(result.item.id) if result.item.id else None,
            "total_qty_on_hand": str(result.item.total_qty_on_hand),
            "total_stock_value": str(result.item.total_stock_value),
            "current_avg_cost": str(result.item.current_avg_cost),
        }

        return Response(response_data, status=status.HTTP_201_CREATED)


class ProcessTransferView(APIView):

    def post(self, request, *args, **kwargs):
        serializer = ProcessTransferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = cast(Dict[str, Any], serializer.validated_data)

        item_repo = DjangoInventoryItemRepository()
        transfer_repo = DjangoTransferRepository()

        use_case = ProcessTransferUseCase(item_repo, transfer_repo)

        try:
            result = use_case.execute(data)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        response_data = {
            "status": "success",
            "message": "Stock transfer processed successfully.",
            "transfer_id": str(result.transfer.id) if result.transfer.id else None,
            "item_id": str(result.item.id) if result.item.id else None,
            "from_warehouse_id": str(result.transfer.from_warehouse_id),
            "to_warehouse_id": str(result.transfer.to_warehouse_id),
            "quantity": str(result.transfer.quantity),
        }

        return Response(response_data, status=status.HTTP_201_CREATED)