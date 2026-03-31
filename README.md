# Seneca Coffee Shop — Django Backend

REST API for the Seneca Coffee Shop. Built with Django + Django REST Framework.

---

## Setup (do this once)

```bash
# 1. Create virtual environment
python3 -m venv venv

# 2. Activate it
#    Mac/Linux:
source venv/bin/activate
#    Windows:
venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run migrations (creates the database tables)
python manage.py migrate

# 5. Create an admin user so you can add data
python manage.py createsuperuser
```

## Run the server

```bash
# Make sure venv is active first (step 2 above), then:
python manage.py runserver
```

API available at: **http://localhost:8000**

Admin panel: **http://localhost:8000/admin**

---

## API Endpoints

### Menu

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/categories/` | All categories with their products |
| GET | `/api/categories/<id>/` | Single category |
| GET | `/api/products/` | All available products |
| GET | `/api/products/?category=<id>` | Products filtered by category |
| GET | `/api/products/<id>/` | Single product |

### Orders (Customer)

| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/orders/` | Place a new order |
| GET | `/api/orders/?clerk_user_id=xxx` | Order history for a user |
| GET | `/api/orders/<id>/` | Order details + status |

### Orders (Staff — requires auth)

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/staff/orders/` | Active orders queue |
| PATCH | `/api/staff/orders/<id>/status/` | Update order status |

> **Note:** Staff endpoints require a Clerk JWT in the `Authorization: Bearer <token>` header.
> During development, `SKIP_CLERK_AUTH = True` in `settings.py` bypasses this.

---

## Frontend (Next.js) Notes

CORS is configured to allow requests from `http://localhost:3000`.

Example fetch:
```js
// Get all categories with products
const res = await fetch('http://localhost:8000/api/categories/');
const categories = await res.json();

// Place an order
const res = await fetch('http://localhost:8000/api/orders/', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    items: [{ product_id: 1, quantity: 2 }],
    customer_name: 'John',
    customer_email: 'john@example.com',
    pickup_type: 'ASAP',
    payment_method: 'PAY_AT_PICKUP',
  }),
});
const order = await res.json();
```

---

## Common errors

**`ModuleNotFoundError: No module named 'rest_framework'`**
→ You forgot to activate the venv or run `pip install -r requirements.txt`

**`django.db.utils.OperationalError: no such table`**
→ Run `python manage.py migrate`

**CORS error in browser**
→ Make sure Django server is running on port 8000 and Next.js on port 3000
