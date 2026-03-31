from django.urls import path
from . import views

urlpatterns = [
    path('orders/', views.OrderListCreateView.as_view(), name='order-list-create'),
    path('orders/<int:pk>/', views.OrderDetailView.as_view(), name='order-detail'),
    path('staff/orders/', views.StaffOrderQueueView.as_view(), name='staff-order-queue'),
    path('staff/orders/<int:pk>/status/', views.StaffStatusUpdateView.as_view(), name='staff-status-update'),
]
