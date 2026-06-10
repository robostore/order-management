from datetime import datetime, timedelta, timezone

from flask import Blueprint, render_template
from flask_login import login_required
from sqlalchemy import func

from app.models import Customer, Order, OrderItem, Product, db

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@login_required
def index():
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=now.weekday())

    # Today's stats
    today_orders = Order.query.filter(Order.created_at >= today_start).all()
    today_count = len(today_orders)
    today_revenue = sum(o.total_amount or 0 for o in today_orders)

    # This week stats
    week_orders = Order.query.filter(Order.created_at >= week_start).all()
    week_count = len(week_orders)
    week_revenue = sum(o.total_amount or 0 for o in week_orders)

    # Status breakdown
    pending_count = Order.query.filter(Order.status.in_(['new', 'confirmed'])).count()
    processing_count = Order.query.filter_by(status='processing').count()
    dispatched_count = Order.query.filter_by(status='dispatched').count()

    # Totals
    total_customers = Customer.query.count()
    total_products = Product.query.filter_by(is_active=True).count()
    total_orders = Order.query.count()

    # Recent orders
    recent_orders = (Order.query.order_by(Order.created_at.desc()).limit(10).all())

    # Top products this week
    top_products = (
        db.session.query(
            Product.name,
            Product.sku,
            func.sum(OrderItem.quantity).label('total_qty')
        )
        .join(OrderItem, OrderItem.product_id == Product.id)
        .join(Order, Order.id == OrderItem.order_id)
        .filter(Order.created_at >= week_start)
        .group_by(Product.id)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(5)
        .all()
    )

    # Orders by day (last 7 days) for chart
    daily_data = []
    for i in range(6, -1, -1):
        day = today_start - timedelta(days=i)
        next_day = day + timedelta(days=1)
        count = Order.query.filter(
            Order.created_at >= day,
            Order.created_at < next_day
        ).count()
        daily_data.append({
            'date': day.strftime('%a %d/%m'),
            'count': count
        })

    return render_template('dashboard.html',
                           today_count=today_count,
                           today_revenue=today_revenue,
                           week_count=week_count,
                           week_revenue=week_revenue,
                           pending_count=pending_count,
                           processing_count=processing_count,
                           dispatched_count=dispatched_count,
                           total_customers=total_customers,
                           total_products=total_products,
                           total_orders=total_orders,
                           recent_orders=recent_orders,
                           top_products=top_products,
                           daily_data=daily_data)
