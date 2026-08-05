from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from decimal import Decimal

from .models import Warehouse, InventoryItem, InventoryItemBalance, InventoryLot, SaleReservation
from .serializers import (
    ItemSyncSerializer,
    PurchaseSerializer,
    ReserveSerializer,
    ReleaseSerializer,
    CommitSerializer,
    RollbackSerializer,
)


class ItemSyncView(APIView):
    def post(self, request):
        serializer = ItemSyncSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data  # type: ignore

        if data['item_type'] != 'inventory':
            return Response(
                {"action": "IGNORED", "reason": "item_type is not inventory"},
                status=status.HTTP_200_OK
            )

        existing = InventoryItem.objects.filter(foundation_id=data['foundation_id']).first()
        if existing:
            return Response(
                {
                    "message": "Already exists.",
                    "data": {
                        "inventory_item_id": str(existing.id),
                        "item_code": existing.item_code,
                    }
                },
                status=status.HTTP_200_OK
            )

        with transaction.atomic():
            item = InventoryItem.objects.create(
                foundation_id=data['foundation_id'],
                company_id=data['company_id'],
                item_code=data['item_code'],
                name=data['name'],
                unit=data['unit'],
                category_id=data['category_id'],
                inventory_account_id=data['inventory_account_id'],
                revenue_account_id=data['revenue_account_id'],
                expense_account_id=data['expense_account_id'],
            )

            warehouses = Warehouse.objects.filter(
                company_id=data['company_id'], is_active=True
            )

            balances = [
                InventoryItemBalance(
                    company_id=data['company_id'],
                    item=item,
                    warehouse=wh,
                )
                for wh in warehouses
            ]
            InventoryItemBalance.objects.bulk_create(balances)

        return Response(
            {
                "message": f"Inventory item synced. Balances initialised for {len(balances)} warehouses.",
                "data": {
                    "inventory_item_id": str(item.id),
                    "item_code": item.item_code,
                    "warehouses_initialised": len(balances),
                }
            },
            status=status.HTTP_201_CREATED
        )


class PurchaseView(APIView):
    def post(self, request):
        serializer = PurchaseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data  # type: ignore

        existing_lot = InventoryLot.objects.filter(
            foundation_txn_id=data['foundation_txn_id']
        ).first()
        if existing_lot:
            return Response(
                {
                    "message": "Purchase already processed.",
                    "lot_id": str(existing_lot.id),
                },
                status=status.HTTP_200_OK
            )

        try:
            item = InventoryItem.objects.get(item_code=data['item_code'], is_active=True)
        except InventoryItem.DoesNotExist:
            return Response(
                {"error": "ITEM_NOT_FOUND", "message": f"No active item with code {data['item_code']}."},
                status=status.HTTP_404_NOT_FOUND
            )

        vendor = data['vendor_info']

        with transaction.atomic():
            lot = InventoryLot.objects.create(
                company_id=item.company_id,
                item=item,
                purchase_date=data['purchase_date'],
                vendor_name=vendor['name'],
                vendor_tin=vendor['tin'],
                receipt_no=vendor['receipt_no'],
                machine_no=vendor.get('machine_no'),
                original_qty=data['qty'],
                remaining_qty=data['qty'],
                unit_cost=data['unit_cost'],
                status='STOCK',
                foundation_txn_id=data['foundation_txn_id'],
            )

            old_total_value = item.total_qty_on_hand * (item.current_avg_cost or Decimal('0'))
            new_purchase_value = data['qty'] * data['unit_cost']
            new_total_qty = item.total_qty_on_hand + data['qty']

            if new_total_qty > 0:
                item.current_avg_cost = (old_total_value + new_purchase_value) / new_total_qty

            item.total_qty_on_hand = new_total_qty
            item.total_stock_value = item.total_stock_value + new_purchase_value
            item.save()

        return Response(
            {
                "message": "Purchase processed. Stock lot created.",
                "lot_id": str(lot.id),
                "item_code": item.item_code,
                "qty_added": str(data['qty']),
                "new_total_qty": str(item.total_qty_on_hand),
            },
            status=status.HTTP_201_CREATED
        )


class ReserveView(APIView):
    def post(self, request):
        serializer = ReserveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data  # type: ignore

        existing = SaleReservation.objects.filter(
            foundation_txn_id=data['foundation_txn_id']
        ).first()
        if existing:
            return Response(
                {"message": "Already reserved.", "reservation_id": str(existing.id)},
                status=status.HTTP_200_OK
            )

        try:
            item = InventoryItem.objects.get(item_code=data['item_code'], is_active=True)
        except InventoryItem.DoesNotExist:
            return Response(
                {"error": "ITEM_NOT_FOUND", "message": f"No active item with code {data['item_code']}."},
                status=status.HTTP_404_NOT_FOUND
            )

        available = item.total_qty_on_hand - item.total_qty_reserved
        if available < data['quantity']:
            return Response(
                {"error": "INSUFFICIENT_STOCK", "available": str(available), "requested": str(data['quantity'])},
                status=status.HTTP_409_CONFLICT
            )

        with transaction.atomic():
            reservation = SaleReservation.objects.create(
                company_id=item.company_id,
                item=item,
                foundation_txn_id=data['foundation_txn_id'],
                qty=data['quantity'],
                status='RESERVED',
            )
            item.total_qty_reserved = item.total_qty_reserved + data['quantity']
            item.save()

        return Response(
            {
                "message": "Stock reserved.",
                "reservation_id": str(reservation.id),
                "item_code": item.item_code,
                "qty_reserved": str(data['quantity']),
            },
            status=status.HTTP_201_CREATED
        )


class ReleaseView(APIView):
    def post(self, request):
        serializer = ReleaseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data  # type: ignore

        try:
            reservation = SaleReservation.objects.get(foundation_txn_id=data['foundation_txn_id'])
        except SaleReservation.DoesNotExist:
            return Response(
                {"error": "RESERVATION_NOT_FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        if reservation.status in ('CANCELLED', 'REJECTED'):
            return Response(
                {"message": "Already released.", "action": "ALREADY_RELEASED"},
                status=status.HTTP_200_OK
            )

        with transaction.atomic():
            item = reservation.item
            item.total_qty_reserved = item.total_qty_reserved - reservation.qty
            item.save()

            reservation.status = 'CANCELLED'
            reservation.save()

        return Response(
            {"message": "Reservation released.", "reservation_id": str(reservation.id)},
            status=status.HTTP_200_OK
        )


class CommitView(APIView):
    def post(self, request):
        serializer = CommitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data  # type: ignore

        try:
            reservation = SaleReservation.objects.get(foundation_txn_id=data['foundation_txn_id'])
        except SaleReservation.DoesNotExist:
            return Response(
                {"error": "RESERVATION_NOT_FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        if reservation.status == 'VERIFIED':
            return Response(
                {"message": "Already committed.", "cogs_amount": str(reservation.cogs_amount)},
                status=status.HTTP_200_OK
            )

        with transaction.atomic():
            item = reservation.item
            cogs = reservation.qty * (item.current_avg_cost or Decimal('0'))

            item.total_qty_on_hand = item.total_qty_on_hand - reservation.qty
            item.total_qty_reserved = item.total_qty_reserved - reservation.qty
            item.total_stock_value = item.total_stock_value - cogs
            item.save()

            reservation.status = 'VERIFIED'
            reservation.cogs_amount = cogs
            reservation.save()

        return Response(
            {
                "message": "Sale committed. Stock issued.",
                "reservation_id": str(reservation.id),
                "cogs_amount": str(cogs),
                "new_total_qty": str(item.total_qty_on_hand),
            },
            status=status.HTTP_201_CREATED
        )


class RollbackView(APIView):
    def post(self, request):
        serializer = RollbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        foundation_txn_id = data['foundation_txn_id']

        # 1. Try to find if foundation_txn_id matches an InventoryLot (Purchase)
        try:
            lot = InventoryLot.objects.get(foundation_txn_id=foundation_txn_id)
            
            if lot.status == 'VOIDED':
                return Response(
                    {"message": "Transaction already voided.", "action": "ALREADY_VOIDED"},
                    status=status.HTTP_200_OK
                )
            
            with transaction.atomic():
                item = lot.item
                purchase_value = lot.original_qty * lot.unit_cost
                item.total_qty_on_hand = item.total_qty_on_hand - lot.original_qty
                item.total_stock_value = item.total_stock_value - purchase_value
                item.save()
                
                lot.status = 'VOIDED'
                lot.save()
                
            return Response(
                {"message": "Purchase transaction voided.", "action": "VOIDED"},
                status=status.HTTP_200_OK
            )
            
        except InventoryLot.DoesNotExist:
            pass

        # 2. Try to find if foundation_txn_id matches a SaleReservation (Sale)
        try:
            reservation = SaleReservation.objects.get(foundation_txn_id=foundation_txn_id)
            
            if reservation.status == 'VOIDED':
                return Response(
                    {"message": "Transaction already voided.", "action": "ALREADY_VOIDED"},
                    status=status.HTTP_200_OK
                )
            
            if reservation.status == 'VERIFIED':
                with transaction.atomic():
                    item = reservation.item
                    item.total_qty_on_hand = item.total_qty_on_hand + reservation.qty
                    item.total_stock_value = item.total_stock_value + (reservation.cogs_amount or Decimal('0'))
                    item.save()
                    
                    reservation.status = 'VOIDED'
                    reservation.save()
                    
                return Response(
                    {"message": "Sale transaction voided.", "action": "VOIDED"},
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {"error": "Only committed transactions with VERIFIED status can be rolled back."},
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        except SaleReservation.DoesNotExist:
            return Response(
                {"error": "TRANSACTION_NOT_FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )