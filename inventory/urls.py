from django.urls import path
from .views import ItemSyncView, PurchaseView, ReserveView, ReleaseView, CommitView, RollbackView 

urlpatterns = [
    path('internal/items/sync/', ItemSyncView.as_view(), name='item-sync'),
    path('movements/purchase/', PurchaseView.as_view(), name='purchase-create'),
    path('movements/reserve/', ReserveView.as_view(), name='sale-reserve'),
    path('movements/release/', ReleaseView.as_view(), name='sale-release'),
    path('movements/commit/', CommitView.as_view(), name='sale-commit'),
    path('movements/rollback/', RollbackView.as_view(), name='item-rollback'),
]