"""Seed the database with sample furniture hardware products and demo data."""
import random
from datetime import datetime, timedelta, timezone

from app import create_app
from app.models import Category, Customer, Order, OrderItem, OrderStatusLog, Product, User, db

app = create_app()

CATEGORIES = [
    ('Cabinet Handles', 'Pull handles for cabinets and drawers'),
    ('Door Handles', 'Main door and room door handles'),
    ('Knobs', 'Round and decorative knobs'),
    ('Mortise Handles', 'Mortise lock handle sets'),
    ('Drawer Pulls', 'Pulls and slides for drawers'),
    ('Hinges', 'Door and cabinet hinges'),
    ('Door Locks', 'Locks and latches'),
    ('Tower Bolts & Aldrops', 'Tower bolts, aldrops, and door accessories'),
]

PRODUCTS = [
    # Cabinet Handles
    ('CH-001', 'Cabinet Handle Chrome 4"', 'Cabinet Handles', 45, 'pcs', 500),
    ('CH-002', 'Cabinet Handle Chrome 6"', 'Cabinet Handles', 55, 'pcs', 400),
    ('CH-003', 'Cabinet Handle Chrome 8"', 'Cabinet Handles', 75, 'pcs', 300),
    ('CH-004', 'Cabinet Handle SS Matt 4"', 'Cabinet Handles', 50, 'pcs', 450),
    ('CH-005', 'Cabinet Handle SS Matt 6"', 'Cabinet Handles', 65, 'pcs', 350),
    ('CH-006', 'Cabinet Handle Antique 4"', 'Cabinet Handles', 60, 'pcs', 200),
    ('CH-007', 'Cabinet Handle Rose Gold 4"', 'Cabinet Handles', 70, 'pcs', 250),
    ('CH-008', 'Cabinet Handle Black Matt 6"', 'Cabinet Handles', 65, 'pcs', 300),

    # Door Handles
    ('DH-001', 'Main Door Handle SS 12"', 'Door Handles', 350, 'pair', 100),
    ('DH-002', 'Main Door Handle SS 18"', 'Door Handles', 480, 'pair', 80),
    ('DH-003', 'Main Door Handle SS 24"', 'Door Handles', 650, 'pair', 60),
    ('DH-004', 'Door Handle Antique Brass 10"', 'Door Handles', 420, 'pair', 50),
    ('DH-005', 'Door Handle Black 12"', 'Door Handles', 380, 'pair', 70),
    ('DH-006', 'Door Handle Rose Gold 12"', 'Door Handles', 520, 'pair', 40),

    # Knobs
    ('KN-001', 'Round Knob Brass 25mm', 'Knobs', 25, 'pcs', 1000),
    ('KN-002', 'Round Knob Chrome 25mm', 'Knobs', 20, 'pcs', 800),
    ('KN-003', 'Round Knob Chrome 32mm', 'Knobs', 28, 'pcs', 600),
    ('KN-004', 'Ceramic Knob White 30mm', 'Knobs', 35, 'pcs', 500),
    ('KN-005', 'Crystal Knob Clear 30mm', 'Knobs', 45, 'pcs', 400),
    ('KN-006', 'Square Knob SS 25mm', 'Knobs', 30, 'pcs', 600),
    ('KN-007', 'Mushroom Knob Chrome 30mm', 'Knobs', 22, 'pcs', 700),

    # Mortise Handles
    ('MH-001', 'Mortise Handle Set Chrome', 'Mortise Handles', 850, 'set', 80),
    ('MH-002', 'Mortise Handle Set Antique', 'Mortise Handles', 950, 'set', 60),
    ('MH-003', 'Mortise Handle Set SS Matt', 'Mortise Handles', 780, 'set', 90),
    ('MH-004', 'Mortise Handle Set Black', 'Mortise Handles', 900, 'set', 50),
    ('MH-005', 'Mortise Handle Set Rose Gold', 'Mortise Handles', 1100, 'set', 40),
    ('MH-006', 'Mortise Handle Set Premium SS', 'Mortise Handles', 1500, 'set', 30),

    # Drawer Pulls
    ('DP-001', 'Drawer Pull Chrome 96mm', 'Drawer Pulls', 35, 'pcs', 400),
    ('DP-002', 'Drawer Pull Chrome 128mm', 'Drawer Pulls', 42, 'pcs', 350),
    ('DP-003', 'Drawer Pull SS Matt 96mm', 'Drawer Pulls', 40, 'pcs', 300),
    ('DP-004', 'Drawer Pull Black 96mm', 'Drawer Pulls', 38, 'pcs', 250),

    # Hinges
    ('HN-001', 'Cabinet Hinge SS Full Overlay', 'Hinges', 30, 'pcs', 800),
    ('HN-002', 'Cabinet Hinge SS Half Overlay', 'Hinges', 28, 'pcs', 600),
    ('HN-003', 'Door Hinge SS 4"x3"', 'Hinges', 120, 'pair', 200),
    ('HN-004', 'Door Hinge SS 5"x3"', 'Hinges', 150, 'pair', 150),
    ('HN-005', 'Soft Close Hinge Hydraulic', 'Hinges', 65, 'pcs', 500),

    # Door Locks
    ('DL-001', 'Cylindrical Lock SS', 'Door Locks', 280, 'pcs', 100),
    ('DL-002', 'Mortise Lock Body 6"', 'Door Locks', 180, 'pcs', 120),
    ('DL-003', 'Mortise Lock Body 8"', 'Door Locks', 220, 'pcs', 80),
    ('DL-004', 'Night Latch Lock', 'Door Locks', 320, 'pcs', 60),
    ('DL-005', 'Pad Lock 65mm', 'Door Locks', 150, 'pcs', 200),

    # Tower Bolts & Aldrops
    ('TB-001', 'Tower Bolt SS 4"', 'Tower Bolts & Aldrops', 40, 'pcs', 500),
    ('TB-002', 'Tower Bolt SS 6"', 'Tower Bolts & Aldrops', 55, 'pcs', 400),
    ('TB-003', 'Tower Bolt SS 8"', 'Tower Bolts & Aldrops', 70, 'pcs', 300),
    ('AD-001', 'Aldrop SS 8"', 'Tower Bolts & Aldrops', 85, 'pcs', 200),
    ('AD-002', 'Aldrop SS 10"', 'Tower Bolts & Aldrops', 110, 'pcs', 150),
    ('AD-003', 'Aldrop Antique 10"', 'Tower Bolts & Aldrops', 130, 'pcs', 100),
]

SAMPLE_CUSTOMERS = [
    ('Sharma Hardware', '919876543210', 'Delhi', 'Karol Bagh, Delhi', 'Delhi', '110005'),
    ('Gupta Trading Co', '919876543211', 'Jaipur', 'MI Road, Jaipur', 'Rajasthan', '302001'),
    ('Patel Hardware Store', '919876543212', 'Ahmedabad', 'CG Road, Ahmedabad', 'Gujarat', '380009'),
    ('Singh & Sons', '919876543213', 'Ludhiana', 'Gill Road, Ludhiana', 'Punjab', '141003'),
    ('Rajesh Hardware', '919876543214', 'Mumbai', 'Lohar Chawl, Mumbai', 'Maharashtra', '400002'),
    ('Modern Hardware', '919876543215', 'Bengaluru', 'SP Road, Bengaluru', 'Karnataka', '560002'),
    ('Agarwal Traders', '919876543216', 'Kolkata', 'Burrabazar, Kolkata', 'West Bengal', '700007'),
    ('Krishna Hardware', '919876543217', 'Hyderabad', 'Begum Bazaar, Hyderabad', 'Telangana', '500012'),
    ('Mishra Building Materials', '919876543218', 'Lucknow', 'Aminabad, Lucknow', 'Uttar Pradesh', '226018'),
    ('Jain Hardware Mart', '919876543219', 'Indore', 'Sarafa Bazaar, Indore', 'Madhya Pradesh', '452002'),
]


def seed():
    with app.app_context():
        db.drop_all()
        db.create_all()

        # Create admin users
        owner = User(username='admin', name='Admin (Owner)', role='owner')
        owner.set_password('admin123')
        db.session.add(owner)

        helper1 = User(username='helper1', name='Helper 1', role='helper')
        helper1.set_password('helper123')
        db.session.add(helper1)

        helper2 = User(username='helper2', name='Helper 2', role='helper')
        helper2.set_password('helper123')
        db.session.add(helper2)

        # Create categories
        cat_map = {}
        for name, desc in CATEGORIES:
            cat = Category(name=name, description=desc)
            db.session.add(cat)
            cat_map[name] = cat

        db.session.flush()

        # Create products
        prod_list = []
        for sku, name, cat_name, price, unit, stock in PRODUCTS:
            product = Product(
                sku=sku, name=name, category_id=cat_map[cat_name].id,
                price=price, unit=unit, stock=stock,
            )
            db.session.add(product)
            prod_list.append(product)

        db.session.flush()

        # Create customers
        customers = []
        for name, phone, city, address, state, pincode in SAMPLE_CUSTOMERS:
            c = Customer(
                name=name, phone=phone, city=city,
                address=address, state=state, pincode=pincode,
            )
            db.session.add(c)
            customers.append(c)

        db.session.flush()

        # Create sample orders (last 14 days)
        now = datetime.now(timezone.utc)
        order_num = 1
        for days_ago in range(14, -1, -1):
            day = now - timedelta(days=days_ago)
            num_orders = random.randint(3, 8)

            for _ in range(num_orders):
                customer = random.choice(customers)
                order = Order(
                    order_number=f'ORD-{order_num:06d}',
                    customer_id=customer.id,
                    delivery_address=customer.address or '',
                    source=random.choice(['dashboard', 'dashboard', 'whatsapp']),
                    created_by_id=owner.id,
                    created_at=day.replace(
                        hour=random.randint(8, 18),
                        minute=random.randint(0, 59),
                    ),
                )

                # Random status progression
                statuses = ['new', 'confirmed', 'processing', 'dispatched', 'delivered']
                if days_ago > 5:
                    status_idx = random.randint(3, 4)
                elif days_ago > 2:
                    status_idx = random.randint(1, 3)
                else:
                    status_idx = random.randint(0, 2)

                order.status = statuses[status_idx]
                if status_idx >= 1:
                    order.confirmed_at = order.created_at + timedelta(hours=1)
                if status_idx >= 3:
                    order.dispatched_at = order.created_at + timedelta(hours=4)
                if status_idx >= 4:
                    order.delivered_at = order.created_at + timedelta(days=1)

                db.session.add(order)
                db.session.flush()

                # Add 1-5 items per order
                num_items = random.randint(1, 5)
                selected = random.sample(prod_list, min(num_items, len(prod_list)))
                total = 0
                for product in selected:
                    qty = random.randint(5, 100)
                    item = OrderItem(
                        order_id=order.id, product_id=product.id,
                        quantity=qty, unit_price=product.price,
                    )
                    total += qty * product.price
                    db.session.add(item)

                order.total_amount = total

                log = OrderStatusLog(
                    order_id=order.id, new_status='new',
                    changed_by_id=owner.id, note='Order created',
                    created_at=order.created_at,
                )
                db.session.add(log)

                order_num += 1

        db.session.commit()
        print(f'Seeded: {len(PRODUCTS)} products, {len(SAMPLE_CUSTOMERS)} customers, '
              f'{order_num - 1} orders')


if __name__ == '__main__':
    seed()
