from datetime import datetime, timezone

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from sqlalchemy.exc import IntegrityError

from app.models import (
    ORDER_STATUSES, Customer, Order, OrderItem, OrderStatusLog, Product, db,
)
from app.services.order_service import generate_order_number

orders_bp = Blueprint('orders', __name__)


@orders_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    search = request.args.get('search', '').strip()

    query = Order.query

    if status:
        query = query.filter_by(status=status)
    if search:
        query = query.join(Customer).filter(
            db.or_(
                Order.order_number.ilike(f'%{search}%'),
                Customer.name.ilike(f'%{search}%'),
                Customer.phone.ilike(f'%{search}%'),
            )
        )

    orders = query.order_by(Order.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )

    return render_template('orders/index.html',
                           orders=orders,
                           statuses=ORDER_STATUSES,
                           current_status=status,
                           search=search)


@orders_bp.route('/new', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        customer_id = request.form.get('customer_id', type=int)
        delivery_address = request.form.get('delivery_address', '').strip()
        notes = request.form.get('notes', '').strip()

        if not customer_id:
            flash('Please select a customer.', 'danger')
            return redirect(url_for('orders.create'))

        product_ids = request.form.getlist('product_id[]')
        quantities = request.form.getlist('quantity[]')

        for _attempt in range(3):
            try:
                order = Order(
                    order_number=generate_order_number(),
                    customer_id=customer_id,
                    delivery_address=delivery_address,
                    notes=notes,
                    source='dashboard',
                    created_by_id=current_user.id,
                )
                db.session.add(order)

                for pid, qty in zip(product_ids, quantities):
                    if not pid or not qty:
                        continue
                    product = db.session.get(Product, int(pid))
                    if product:
                        item = OrderItem(
                            order=order,
                            product_id=product.id,
                            quantity=int(qty),
                            unit_price=product.price,
                        )
                        db.session.add(item)

                db.session.flush()
                order.recalculate_total()

                log = OrderStatusLog(
                    order=order, new_status='new',
                    changed_by_id=current_user.id, note='Order created'
                )
                db.session.add(log)
                db.session.commit()

                flash(f'Order {order.order_number} created successfully!', 'success')
                return redirect(url_for('orders.detail', order_id=order.id))
            except IntegrityError:
                db.session.rollback()

        flash('Could not create order. Please try again.', 'danger')
        return redirect(url_for('orders.create'))

    customers = Customer.query.order_by(Customer.name).all()
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    return render_template('orders/create.html', customers=customers, products=products)


@orders_bp.route('/<int:order_id>')
@login_required
def detail(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('orders.index'))

    logs = order.status_history.order_by(OrderStatusLog.created_at.desc()).all()
    return render_template('orders/detail.html',
                           order=order, logs=logs, statuses=ORDER_STATUSES)


@orders_bp.route('/<int:order_id>/status', methods=['POST'])
@login_required
def update_status(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('orders.index'))

    new_status = request.form.get('status')
    note = request.form.get('note', '').strip()

    if new_status not in ORDER_STATUSES:
        flash('Invalid status.', 'danger')
        return redirect(url_for('orders.detail', order_id=order.id))

    old_status = order.status
    order.status = new_status
    now = datetime.now(timezone.utc)

    if new_status == 'confirmed':
        order.confirmed_at = now
    elif new_status == 'dispatched':
        order.dispatched_at = now
    elif new_status == 'delivered':
        order.delivered_at = now

    log = OrderStatusLog(
        order=order, old_status=old_status, new_status=new_status,
        changed_by_id=current_user.id, note=note,
    )
    db.session.add(log)
    db.session.commit()

    flash(f'Order status updated to {new_status}.', 'success')
    return redirect(url_for('orders.detail', order_id=order.id))


@orders_bp.route('/<int:order_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('orders.index'))

    if order.status not in ('new', 'confirmed'):
        flash('Cannot edit an order that is already processing or dispatched.', 'warning')
        return redirect(url_for('orders.detail', order_id=order.id))

    if request.method == 'POST':
        order.delivery_address = request.form.get('delivery_address', '').strip()
        order.notes = request.form.get('notes', '').strip()

        # Remove old items and add new ones
        OrderItem.query.filter_by(order_id=order.id).delete()

        product_ids = request.form.getlist('product_id[]')
        quantities = request.form.getlist('quantity[]')

        for pid, qty in zip(product_ids, quantities):
            if not pid or not qty:
                continue
            product = db.session.get(Product, int(pid))
            if product:
                item = OrderItem(
                    order=order,
                    product_id=product.id,
                    quantity=int(qty),
                    unit_price=product.price,
                )
                db.session.add(item)

        db.session.flush()
        order.recalculate_total()
        db.session.commit()

        flash(f'Order {order.order_number} updated.', 'success')
        return redirect(url_for('orders.detail', order_id=order.id))

    customers = Customer.query.order_by(Customer.name).all()
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    return render_template('orders/edit.html',
                           order=order, customers=customers, products=products)


@orders_bp.route('/search-products')
@login_required
def search_products():
    q = request.args.get('q', '').strip()
    if len(q) < 1:
        return jsonify([])
    products = Product.query.filter(
        Product.is_active.is_(True),
        db.or_(
            Product.sku.ilike(f'%{q}%'),
            Product.name.ilike(f'%{q}%'),
        )
    ).limit(10).all()
    return jsonify([{
        'id': p.id, 'sku': p.sku, 'name': p.name,
        'price': p.price, 'unit': p.unit, 'stock': p.stock,
    } for p in products])
