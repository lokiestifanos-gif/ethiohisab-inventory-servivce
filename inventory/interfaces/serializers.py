from rest_framework import serializers


class ItemSyncSerializer(serializers.Serializer):
    foundation_id = serializers.UUIDField()
    company_id = serializers.UUIDField()
    item_code = serializers.CharField(max_length=100)
    name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    item_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    unit = serializers.CharField(max_length=50, required=False, allow_blank=True)
    uom = serializers.CharField(max_length=50, required=False, allow_blank=True)
    total_qty_on_hand = serializers.DecimalField(max_digits=15, decimal_places=4, required=False)
    total_qty_reserved = serializers.DecimalField(max_digits=15, decimal_places=4, required=False)
    total_stock_value = serializers.DecimalField(max_digits=15, decimal_places=4, required=False)
    current_avg_cost = serializers.DecimalField(max_digits=15, decimal_places=4, required=False)
    is_active = serializers.BooleanField(required=False, default=True)


class ProcessPurchaseSerializer(serializers.Serializer):
    company_id = serializers.UUIDField()
    foundation_txn_id = serializers.UUIDField()
    item_id = serializers.UUIDField(required=False, allow_null=True)
    item_code = serializers.CharField(max_length=100, required=False, allow_blank=True)
    purchase_date = serializers.DateField()
    vendor_name = serializers.CharField(max_length=255)
    vendor_tin = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")
    receipt_no = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    machine_no = serializers.CharField(max_length=100, required=False, allow_null=True, allow_blank=True)
    quantity = serializers.DecimalField(max_digits=15, decimal_places=4)
    unit_cost = serializers.DecimalField(max_digits=15, decimal_places=4)


class ProcessSaleSerializer(serializers.Serializer):
    company_id = serializers.UUIDField()
    foundation_txn_id = serializers.UUIDField()
    item_id = serializers.UUIDField(required=False, allow_null=True)
    item_code = serializers.CharField(max_length=100, required=False, allow_blank=True)
    quantity = serializers.DecimalField(max_digits=15, decimal_places=4, required=False, default=0)
    action = serializers.ChoiceField(choices=["RESERVE", "RELEASE", "COMMIT"])


class ProcessAdjustmentSerializer(serializers.Serializer):
    company_id = serializers.UUIDField()
    foundation_txn_id = serializers.UUIDField()
    item_id = serializers.UUIDField(required=False, allow_null=True)
    item_code = serializers.CharField(max_length=100, required=False, allow_blank=True)
    adjustment_type = serializers.ChoiceField(choices=["IN", "OUT"])
    quantity = serializers.DecimalField(max_digits=15, decimal_places=4)
    unit_cost = serializers.DecimalField(max_digits=15, decimal_places=4, required=False)
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class ProcessTransferSerializer(serializers.Serializer):
    company_id = serializers.UUIDField()
    foundation_txn_id = serializers.UUIDField()
    item_id = serializers.UUIDField(required=False, allow_null=True)
    item_code = serializers.CharField(max_length=100, required=False, allow_blank=True)
    from_warehouse_id = serializers.UUIDField()
    to_warehouse_id = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=15, decimal_places=4)