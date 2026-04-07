# orders/admin.py
from django.contrib import admin
from .models import Order, OrderItem, OrderStatusHistory, Payment

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0

class StatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ['old_status', 'new_status', 'changed_by', 'changed_at']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'status', 'pickup_type', 'total', 'created_at']
    list_filter = ['status', 'pickup_type']
    inlines = [OrderItemInline, StatusHistoryInline]

admin.site.register(Payment)