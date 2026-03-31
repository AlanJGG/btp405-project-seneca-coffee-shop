import uuid
from django.db import models
from menu.models import Product


class Order(models.Model):
    class Status(models.TextChoices):
        PLACED   = 'PLACED',   'Placed'
        IN_PREP  = 'IN_PREP',  'In Preparation'
        READY    = 'READY',    'Ready for Pickup'
        CANCELLED = 'CANCELLED', 'Cancelled'

    class PickupType(models.TextChoices):
        ASAP      = 'ASAP',      'As soon as possible'
        SCHEDULED = 'SCHEDULED', 'Scheduled'

    # Unique human-readable order number shown to customers, e.g. ORD-0042
    order_number = models.CharField(max_length=20, unique=True, editable=False)

    # Clerk user id — nullable so guest checkout works
    clerk_user_id = models.CharField(max_length=200, blank=True, null=True, db_index=True)

    # Contact info (guests won't have a Clerk account)
    customer_name  = models.CharField(max_length=200, blank=True)
    customer_email = models.EmailField(blank=True)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLACED)

    pickup_type = models.CharField(max_length=20, choices=PickupType.choices, default=PickupType.ASAP)
    pickup_time = models.DateTimeField(null=True, blank=True)  # only for SCHEDULED

    total = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Valid status transitions — prevents illegal jumps
    VALID_TRANSITIONS = {
        Status.PLACED:    [Status.IN_PREP, Status.CANCELLED],
        Status.IN_PREP:   [Status.READY, Status.CANCELLED],
        Status.READY:     [],
        Status.CANCELLED: [],
    }

    def save(self, *args, **kwargs):
        if not self.order_number:
            # Generate a sequential friendly order number
            last = Order.objects.order_by('id').last()
            next_id = (last.id + 1) if last else 1
            self.order_number = f'ORD-{next_id:04d}'
        super().save(*args, **kwargs)

    def can_transition_to(self, new_status):
        return new_status in self.VALID_TRANSITIONS.get(self.status, [])

    def __str__(self):
        return f'{self.order_number} ({self.status})'


class OrderItem(models.Model):
    order   = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)

    # Snapshot price at time of order — so price changes don't affect old orders
    unit_price = models.DecimalField(max_digits=6, decimal_places=2)
    quantity   = models.PositiveIntegerField(default=1)

    # JSON field for customizations/options chosen by the customer
    selected_options = models.JSONField(default=list, blank=True)
    notes = models.TextField(blank=True)

    @property
    def subtotal(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f'{self.quantity}x {self.product.name} (Order {self.order.order_number})'


class OrderStatusHistory(models.Model):
    """Audit trail of every status change on an order."""
    order      = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='status_history')
    old_status = models.CharField(max_length=20)
    new_status = models.CharField(max_length=20)
    changed_by = models.CharField(max_length=200, blank=True)  # Clerk user id of staff
    changed_at = models.DateTimeField(auto_now_add=True)
    note       = models.TextField(blank=True)

    class Meta:
        ordering = ['-changed_at']

    def __str__(self):
        return f'{self.order.order_number}: {self.old_status} → {self.new_status}'


class Payment(models.Model):
    class Method(models.TextChoices):
        PAY_AT_PICKUP = 'PAY_AT_PICKUP', 'Pay at Pickup'
        ONLINE        = 'ONLINE',        'Online (Stripe)'

    class PaymentStatus(models.TextChoices):
        PENDING   = 'PENDING',   'Pending'
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED    = 'FAILED',    'Failed'
        REFUNDED  = 'REFUNDED',  'Refunded'

    order          = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='payment')
    method         = models.CharField(max_length=20, choices=Method.choices, default=Method.PAY_AT_PICKUP)
    status         = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.PENDING)
    amount         = models.DecimalField(max_digits=8, decimal_places=2)
    stripe_payment_intent = models.CharField(max_length=300, blank=True)  # placeholder for Stripe
    created_at     = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Payment for {self.order.order_number} — {self.method} ({self.status})'
