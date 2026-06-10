from app.models import Customer, Order, OrderItem, OrderStatusLog, Product, db


def generate_order_number():
    last = Order.query.order_by(Order.id.desc()).first()
    next_num = (last.id + 1) if last else 1
    return f'ORD-{next_num:06d}'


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
    """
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
    db.session.commit()

    return order


def get_recent_orders_for_customer(customer_id, limit=5):
    return (Order.query
            .filter_by(customer_id=customer_id)
            .order_by(Order.created_at.desc())
            .limit(limit)
            .all())
