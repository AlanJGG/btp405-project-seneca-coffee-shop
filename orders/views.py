from django.db import transaction
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.views import APIView

from menu.models import Product
from .models import Order, OrderItem, OrderStatusHistory, Payment
from .serializers import (
    OrderSerializer,
    OrderCreateSerializer,
    StatusUpdateSerializer,
)
from .auth import staff_required


# ─────────────────────────────────────────────
# Customer endpoints
# ─────────────────────────────────────────────

class OrderListCreateView(APIView):
    """
    POST /api/orders/      → create a new order
    GET  /api/orders/?clerk_user_id=xxx  → order history for a logged-in customer
    """

    def get(self, request):
        clerk_user_id = request.query_params.get('clerk_user_id')
        if not clerk_user_id:
            return Response({'detail': 'clerk_user_id query param required.'}, status=400)
        orders = Order.objects.filter(clerk_user_id=clerk_user_id).order_by('-created_at')
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data

        # Validate products exist and are available
        product_ids = [item['product_id'] for item in data['items']]
        products = {p.id: p for p in Product.objects.filter(id__in=product_ids)}

        errors = []
        for item in data['items']:
            pid = item['product_id']
            if pid not in products:
                errors.append(f'Product {pid} does not exist.')
            elif not products[pid].available:
                errors.append(f'"{products[pid].name}" is currently unavailable.')
        if errors:
            return Response({'detail': errors}, status=status.HTTP_409_CONFLICT)

        # Create everything in one atomic transaction
        with transaction.atomic():
            order = Order.objects.create(
                clerk_user_id  = data.get('clerk_user_id'),
                customer_name  = data.get('customer_name', ''),
                customer_email = data.get('customer_email', ''),
                pickup_type    = data['pickup_type'],
                pickup_time    = data.get('pickup_time'),
                notes          = data.get('notes', ''),
                status         = Order.Status.PLACED,
            )

            total = 0
            for item_data in data['items']:
                product = products[item_data['product_id']]
                unit_price = product.price
                qty = item_data['quantity']
                OrderItem.objects.create(
                    order            = order,
                    product          = product,
                    unit_price       = unit_price,
                    quantity         = qty,
                    selected_options = item_data.get('selected_options', []),
                    notes            = item_data.get('notes', ''),
                )
                total += unit_price * qty

            order.total = total
            order.save(update_fields=['total'])

            Payment.objects.create(
                order  = order,
                method = data.get('payment_method', Payment.Method.PAY_AT_PICKUP),
                status = Payment.PaymentStatus.PENDING,
                amount = total,
            )

            # Record initial status in history
            OrderStatusHistory.objects.create(
                order      = order,
                old_status = '',
                new_status = Order.Status.PLACED,
                note       = 'Order placed.',
            )

        return Response(
            {
                'orderId':     order.id,
                'orderNumber': order.order_number,
                'status':      order.status,
                'total':       str(order.total),
            },
            status=status.HTTP_201_CREATED,
        )


class OrderDetailView(APIView):
    """GET /api/orders/<id>/ → order details + current status (customer-facing)"""

    def get(self, request, pk):
        try:
            order = Order.objects.prefetch_related('items__product', 'status_history', 'payment').get(pk=pk)
        except Order.DoesNotExist:
            return Response({'detail': 'Order not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(OrderSerializer(order).data)


# ─────────────────────────────────────────────
# Staff endpoints  (protected by Clerk JWT)
# ─────────────────────────────────────────────

class StaffOrderQueueView(APIView):
    """GET /api/staff/orders/ → active orders queue (PLACED + IN_PREP)"""

    @staff_required
    def get(self, request):
        orders = Order.objects.filter(
            status__in=[Order.Status.PLACED, Order.Status.IN_PREP]
        ).prefetch_related('items__product').order_by('created_at')
        return Response(OrderSerializer(orders, many=True).data)


class StaffStatusUpdateView(APIView):
    """PATCH /api/staff/orders/<id>/status/ → update order status"""

    @staff_required
    def patch(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({'detail': 'Order not found.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = StatusUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        new_status = serializer.validated_data['status']
        note = serializer.validated_data.get('note', '')

        if not order.can_transition_to(new_status):
            return Response(
                {'detail': f'Cannot transition from {order.status} to {new_status}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        old_status = order.status
        order.status = new_status
        order.save(update_fields=['status'])

        # Who made the change (from Clerk JWT, set by staff_required decorator)
        changed_by = getattr(request, 'clerk_user_id', '')

        OrderStatusHistory.objects.create(
            order      = order,
            old_status = old_status,
            new_status = new_status,
            changed_by = changed_by,
            note       = note,
        )

        return Response({'orderId': order.id, 'status': order.status})
