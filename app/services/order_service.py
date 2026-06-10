from sqlalchemy.exc import IntegrityError

from app.models import Customer, Order, OrderItem, OrderStatusLog, Product, db


def generate_order_number():
    """Generate next order number based on the highest existing number."""
    last = (Order.query
            .order_by(Order.order_number.desc())
            .first())
    if last:
        num = int(last.order_number.split('-')[1]) + 1
    else:
        num = 1
    return f'ORD-{num:06d}'


def find_or_create_customer(phone, name=None):
    """Find customer by phone or create a new one."""
    customer = Customer.query.filter_by(phone=phone).first()
    if not customer:
        customer = Customer(
            name=name or f'WhatsApp-{phone[-4:]}',
            phone=phone,
        )
        db.session.add(customer)
        db.session.flush()
    return customer


def create_order_from_whatsapp(customer, items_data):
    """Create an order from WhatsApp bot conversation.

    items_data: list of {'sku': str, 'quantity': int}
    Retries on duplicate order number (race condition between concurrent sources).
    Uses savepoints so that a retry rollback doesn't discard the caller's
    pending session objects (e.g. inbound WhatsAppMessage log).
    """
    for _attempt in range(3):
        savepoint = db.session.begin_nested()
        try:
            order = Order(
                order_number=generate_order_number(),
                customer_id=customer.id,
                delivery_address=customer.address or '',
                source='whatsapp',
            )
            db.session.add(order)

            for item in items_data:
                product = Product.query.filter_by(sku=item['sku'].upper(), is_active=True).first()
                if not product:
                    continue
                order_item = OrderItem(
                    order=order,
                    product_id=product.id,
                    quantity=item['quantity'],
                    unit_price=product.price,
                )
                db.session.add(order_item)

            db.session.flush()
            order.recalculate_total()

            log = OrderStatusLog(order=order, new_status='new', note='Order via WhatsApp')
            db.session.add(log)
            savepoint.commit()
            return order
        except IntegrityError:
            savepoint.rollback()
    return None


def get_recent_orders_for_customer(customer_id, limit=5):
    return (Order.query
            .filter_by(customer_id=customer_id)
            .order_by(Order.created_at.desc())
            .limit(limit)
            .all())
