import uuid
from decimal import Decimal
from django.db import models


class Warehouse(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company_id = models.UUIDField()
    name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class InventoryItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    foundation_id = models.UUIDField(unique=True)
    company_id = models.UUIDField()
    item_code = models.CharField(max_length=100)
    name = models.CharField(max_length=255)
    unit = models.CharField(max_length=50)
    category_id = models.UUIDField()
    inventory_account_id = models.UUIDField()
    revenue_account_id = models.UUIDField()
    expense_account_id = models.UUIDField()

    current_avg_cost = models.DecimalField(max_digits=15, decimal_places=4, null=True, blank=True)
    total_qty_on_hand = models.DecimalField(max_digits=15, decimal_places=4, default=Decimal('0'))
    total_qty_reserved = models.DecimalField(max_digits=15, decimal_places=4, default=Decimal('0'))
    total_stock_value = models.DecimalField(max_digits=15, decimal_places=4, default=Decimal('0'))
    reorder_threshold = models.DecimalField(max_digits=15, decimal_places=4, null=True, blank=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('company_id', 'item_code')

    def __str__(self):
        return self.item_code


class InventoryItemBalance(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company_id = models.UUIDField()
    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name='balances')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='balances')

    qty_on_hand = models.DecimalField(max_digits=15, decimal_places=4, default=Decimal('0'))
    qty_reserved = models.DecimalField(max_digits=15, decimal_places=4, default=Decimal('0'))
    stock_value = models.DecimalField(max_digits=15, decimal_places=4, default=Decimal('0'))

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('company_id', 'warehouse', 'item')

    @property
    def available_stock(self):
        return self.qty_on_hand - self.qty_reserved

    def __str__(self):
        return f"{self.item.item_code} @ {self.warehouse.name}"


class InventoryLot(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company_id = models.UUIDField()
    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name='lots')

    purchase_date = models.DateField()
    vendor_name = models.CharField(max_length=255)
    vendor_tin = models.CharField(max_length=100)
    receipt_no = models.CharField(max_length=100)
    machine_no = models.CharField(max_length=100, null=True, blank=True)

    original_qty = models.DecimalField(max_digits=15, decimal_places=4)
    remaining_qty = models.DecimalField(max_digits=15, decimal_places=4)
    unit_cost = models.DecimalField(max_digits=15, decimal_places=4)

    STATUS_CHOICES = [
        ('STOCK', 'Stock'),
        ('CONSUMED', 'Consumed'),
        ('EXPIRED', 'Expired'),
        ('DAMAGED', 'Damaged'),
        ('TRANSFERRED', 'Transferred'),
        ('VOIDED', 'Voided'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='STOCK')

    foundation_txn_id = models.UUIDField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Lot {self.id} - {self.item.item_code}"


class SaleReservation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company_id = models.UUIDField()
    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name='reservations')

    foundation_txn_id = models.UUIDField(unique=True)
    qty = models.DecimalField(max_digits=15, decimal_places=4)

    STATUS_CHOICES = [
        ('RESERVED', 'Reserved'),
        ('VERIFIED', 'Verified'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled'),
        ('VOIDED', 'Voided'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='RESERVED')

    cogs_amount = models.DecimalField(max_digits=15, decimal_places=4, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Reservation {self.id} - {self.item.item_code} ({self.status})"