from decimal import Decimal
from rest_framework import serializers


class ItemSyncSerializer(serializers.Serializer):
    foundation_id = serializers.UUIDField()
    company_id = serializers.UUIDField()
    item_code = serializers.CharField(max_length=100)
    name = serializers.CharField(min_length=2, max_length=255)
    unit = serializers.CharField(max_length=50)
    item_type = serializers.CharField()
    category_id = serializers.UUIDField()
    inventory_account_id = serializers.UUIDField()
    revenue_account_id = serializers.UUIDField()
    expense_account_id = serializers.UUIDField()


class PurchaseSerializer(serializers.Serializer):
    foundation_txn_id = serializers.UUIDField()
    item_code = serializers.CharField(max_length=100)
    purchase_date = serializers.DateField()
    qty = serializers.DecimalField(max_digits=15, decimal_places=4, min_value=Decimal('0.0001'))
    unit_cost = serializers.DecimalField(max_digits=15, decimal_places=4, min_value=Decimal('0.0001'))
    vendor_name = serializers.CharField(source='vendor_info.name', max_length=255)
    vendor_tin = serializers.CharField(source='vendor_info.tin', max_length=100)
    receipt_no = serializers.CharField(source='vendor_info.receipt_no', max_length=100)
    machine_no = serializers.CharField(source='vendor_info.machine_no', max_length=100, required=False, allow_null=True)


class ReserveSerializer(serializers.Serializer):
    foundation_txn_id = serializers.UUIDField()
    item_code = serializers.CharField(max_length=100)
    quantity = serializers.DecimalField(max_digits=15, decimal_places=4, min_value=Decimal('0.0001'))


class ReleaseSerializer(serializers.Serializer):
    foundation_txn_id = serializers.UUIDField()


class CommitSerializer(serializers.Serializer):
    foundation_txn_id = serializers.UUIDField()
class RollbackSerializer(serializers.Serializer):
    foundation_txn_id = serializers.CharField(max_length=255, required=True)
    reason = serializers.CharField(max_length=255, required=True)
    notes = serializers.CharField(required=False, allow_blank=True)