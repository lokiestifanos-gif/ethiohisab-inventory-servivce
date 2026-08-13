from django.urls import path

from inventory.interfaces.views import (
    ItemSyncView,
    ProcessAdjustmentView,
    ProcessPurchaseView,
    ProcessSaleView,
    ProcessTransferView,
)

urlpatterns = [
    path("sync-item/", ItemSyncView.as_view(), name="sync-item"),
    path("purchases/", ProcessPurchaseView.as_view(), name="process-purchase"),
    path("sales/", ProcessSaleView.as_view(), name="process-sale"),
    path("adjustments/", ProcessAdjustmentView.as_view(), name="process-adjustment"),
    path("transfers/", ProcessTransferView.as_view(), name="process-transfer"),
]