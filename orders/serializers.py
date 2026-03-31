from rest_framework import serializers
from .models import Order, OrderItem, OrderStatusHistory, Payment
from menu.models import Product


class OrderItemInputSerializer(serializers.Serializer):
    """Used only for validating incoming POST /api/orders payload."""
    product_id       = serializers.IntegerField()
    quantity         = serializers.IntegerField(min_value=1)
    selected_options = serializers.ListField(child=serializers.DictField(), required=False, default=list)
    notes            = serializers.CharField(allow_blank=True, required=False, default='')


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    subtotal     = serializers.DecimalField(max_digits=8, decimal_places=2, read_only=True)

    class Meta:
        model  = OrderItem
        fields = ['id', 'product', 'product_name', 'unit_price', 'quantity',
                  'selected_options', 'notes', 'subtotal']


class StatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model  = OrderStatusHistory
        fields = ['old_status', 'new_status', 'changed_by', 'changed_at', 'note']


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Payment
        fields = ['method', 'status', 'amount']


class OrderSerializer(serializers.ModelSerializer):
    items          = OrderItemSerializer(many=True, read_only=True)
    status_history = StatusHistorySerializer(many=True, read_only=True)
    payment        = PaymentSerializer(read_only=True)

    class Meta:
        model  = Order
        fields = [
            'id', 'order_number', 'clerk_user_id',
            'customer_name', 'customer_email',
            'status', 'pickup_type', 'pickup_time',
            'total', 'notes', 'created_at', 'updated_at',
            'items', 'status_history', 'payment',
        ]


class OrderCreateSerializer(serializers.Serializer):
    """Validates the full payload for creating a new order."""
    items          = OrderItemInputSerializer(many=True)
    clerk_user_id  = serializers.CharField(required=False, allow_blank=True, default=None)
    customer_name  = serializers.CharField(required=False, allow_blank=True, default='')
    customer_email = serializers.EmailField(required=False, allow_blank=True, default='')
    pickup_type    = serializers.ChoiceField(choices=Order.PickupType.choices, default=Order.PickupType.ASAP)
    pickup_time    = serializers.DateTimeField(required=False, allow_null=True, default=None)
    notes          = serializers.CharField(required=False, allow_blank=True, default='')
    payment_method = serializers.ChoiceField(choices=Payment.Method.choices, default=Payment.Method.PAY_AT_PICKUP)

    def validate(self, data):
        if not data.get('items'):
            raise serializers.ValidationError({'items': 'Order must have at least one item.'})
        if data['pickup_type'] == Order.PickupType.SCHEDULED and not data.get('pickup_time'):
            raise serializers.ValidationError({'pickup_time': 'pickup_time is required for SCHEDULED orders.'})
        return data


class StatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.Status.choices)
    note   = serializers.CharField(required=False, allow_blank=True, default='')
