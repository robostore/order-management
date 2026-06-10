from datetime import datetime, timezone

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.ext.mutable import MutableDict
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """Admin users who can log into the dashboard."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), default='helper')  # owner, helper
    is_active_user = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Customer(db.Model):
    """Retailers / dealers who place orders."""
    __tablename__ = 'customers'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    alt_phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    city = db.Column(db.String(100))
    state = db.Column(db.String(100))
    pincode = db.Column(db.String(10))
    gst_number = db.Column(db.String(20))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    orders = db.relationship('Order', backref='customer', lazy='dynamic')

    @property
    def total_orders(self):
        return self.orders.count()

    @property
    def total_revenue(self):
        return sum(o.total_amount for o in self.orders if o.total_amount)


class Category(db.Model):
    """Product categories."""
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.String(255))

    products = db.relationship('Product', backref='category', lazy='dynamic')


class Product(db.Model):
    """SKU items in the catalog."""
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'))
    price = db.Column(db.Float, nullable=False, default=0)
    unit = db.Column(db.String(20), default='pcs')  # pcs, set, pair, box
    stock = db.Column(db.Integer, default=0)
    min_order_qty = db.Column(db.Integer, default=1)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    order_items = db.relationship('OrderItem', backref='product', lazy='dynamic')


ORDER_STATUSES = ['new', 'confirmed', 'processing', 'dispatched', 'delivered', 'cancelled']


class Order(db.Model):
    """Customer orders."""
    __tablename__ = 'orders'

    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    status = db.Column(db.String(20), default='new', index=True)
    total_amount = db.Column(db.Float, default=0)
    delivery_address = db.Column(db.Text)
    notes = db.Column(db.Text)
    source = db.Column(db.String(20), default='dashboard')  # dashboard, whatsapp
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    confirmed_at = db.Column(db.DateTime)
    dispatched_at = db.Column(db.DateTime)
    delivered_at = db.Column(db.DateTime)

    items = db.relationship('OrderItem', backref='order', lazy='dynamic',
                            cascade='all, delete-orphan')
    created_by = db.relationship('User', backref='created_orders')
    status_history = db.relationship('OrderStatusLog', backref='order', lazy='dynamic',
                                     cascade='all, delete-orphan')

    @property
    def item_count(self):
        return self.items.count()

    @property
    def total_quantity(self):
        return sum(item.quantity for item in self.items)

    def recalculate_total(self):
        self.total_amount = sum(item.line_total for item in self.items)


class OrderItem(db.Model):
    """Line items within an order."""
    __tablename__ = 'order_items'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Float, nullable=False, default=0)

    @property
    def line_total(self):
        return self.quantity * self.unit_price


class OrderStatusLog(db.Model):
    """Audit trail for order status changes."""
    __tablename__ = 'order_status_logs'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    old_status = db.Column(db.String(20))
    new_status = db.Column(db.String(20), nullable=False)
    changed_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    changed_by = db.relationship('User')


class WhatsAppSession(db.Model):
    """Tracks conversational state for WhatsApp users."""
    __tablename__ = 'whatsapp_sessions'

    id = db.Column(db.Integer, primary_key=True)
    phone = db.Column(db.String(20), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'))
    state = db.Column(db.String(50), default='idle')  # idle, ordering, confirming
    context = db.Column(MutableDict.as_mutable(db.JSON), default=dict)
    last_message_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    customer = db.relationship('Customer')


class WhatsAppMessage(db.Model):
    """Log of all WhatsApp messages for audit."""
    __tablename__ = 'whatsapp_messages'

    id = db.Column(db.Integer, primary_key=True)
    phone = db.Column(db.String(20), nullable=False, index=True)
    direction = db.Column(db.String(10), nullable=False)  # inbound, outbound
    message_type = db.Column(db.String(20), default='text')
    body = db.Column(db.Text)
    wa_message_id = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
