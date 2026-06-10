from datetime import datetime, timedelta, timezone

from flask import Blueprint, render_template, request
from flask_login import login_required
from sqlalchemy import func

from app.models import Customer, Order, OrderItem, Product, db

reports_bp = Blueprint('reports', __name__)


@reports_bp.route('/')
@login_required
def index():
    period = request.args.get('period', 'today')
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    if period == 'today':
        start_date = today_start
        label = 'Today'
    elif period == 'week':
        start_date = today_start - timedelta(days=now.weekday())
        label = 'This Week'
    elif period == 'month':
        start_date = today_start.replace(day=1)
        label = 'This Month'
    elif period == 'custom':
        start_str = request.args.get('start_date', '')
        end_str = request.args.get('end_date', '')
        try:
            start_date = datetime.strptime(start_str, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            end_date = datetime.strptime(end_str, '%Y-%m-%d').replace(tzinfo=timezone.utc) + timedelta(days=1)
        except (ValueError, TypeError):
            start_date = today_start
            end_date = now
        label = f'{start_str} to {end_str}'
    else:
        start_date = today_start
        label = 'Today'

    end_date = now if period != 'custom' else end_date  # noqa: F841

    # Orders in period
    orders = Order.query.filter(
        Order.created_at >= start_date,
        Order.created_at <= end_date
    ).all()

    total_orders = len(orders)
    total_revenue = sum(o.total_amount or 0 for o in orders)
    avg_order_value = total_revenue / total_orders if total_orders else 0

    # Status breakdown
    status_counts = {}
    for o in orders:
        status_counts[o.status] = status_counts.get(o.status, 0) + 1

    # Source breakdown
    dashboard_orders = sum(1 for o in orders if o.source == 'dashboard')
    whatsapp_orders = sum(1 for o in orders if o.source == 'whatsapp')

    # Top customers
    top_customers = (
        db.session.query(
            Customer.name,
            Customer.phone,
            func.count(Order.id).label('order_count'),
            func.sum(Order.total_amount).label('total_spent')
        )
        .join(Order, Order.customer_id == Customer.id)
        .filter(Order.created_at >= start_date, Order.created_at <= end_date)
        .group_by(Customer.id)
        .order_by(func.sum(Order.total_amount).desc())
        .limit(10)
        .all()
    )

    # Top products
    top_products = (
        db.session.query(
            Product.name,
            Product.sku,
            func.sum(OrderItem.quantity).label('total_qty'),
            func.sum(OrderItem.quantity * OrderItem.unit_price).label('total_value')
        )
        .join(OrderItem, OrderItem.product_id == Product.id)
        .join(Order, Order.id == OrderItem.order_id)
        .filter(Order.created_at >= start_date, Order.created_at <= end_date)
        .group_by(Product.id)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(10)
        .all()
    )

    return render_template('reports/index.html',
                           period=period, label=label,
                           total_orders=total_orders,
                           total_revenue=total_revenue,
                           avg_order_value=avg_order_value,
                           status_counts=status_counts,
                           dashboard_orders=dashboard_orders,
                           whatsapp_orders=whatsapp_orders,
                           top_customers=top_customers,
                           top_products=top_products)
