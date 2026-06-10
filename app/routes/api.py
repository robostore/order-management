from flask import Blueprint, jsonify, request
from flask_login import login_required

from app.models import Customer, Order, Product, db

api_bp = Blueprint('api', __name__)


@api_bp.route('/products/search')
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
    ).limit(20).all()

    return jsonify([{
        'id': p.id, 'sku': p.sku, 'name': p.name,
        'price': p.price, 'unit': p.unit, 'stock': p.stock,
        'category': p.category.name if p.category else '',
    } for p in products])


@api_bp.route('/customers/search')
@login_required
def search_customers():
    q = request.args.get('q', '').strip()
    if len(q) < 2:
        return jsonify([])

    customers = Customer.query.filter(
        db.or_(
            Customer.name.ilike(f'%{q}%'),
            Customer.phone.ilike(f'%{q}%'),
        )
    ).limit(10).all()

    return jsonify([{
        'id': c.id, 'name': c.name, 'phone': c.phone,
        'city': c.city or '',
    } for c in customers])


@api_bp.route('/orders/<int:order_id>/status', methods=['GET'])
@login_required
def order_status(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        return jsonify({'error': 'Not found'}), 404

    return jsonify({
        'id': order.id,
        'order_number': order.order_number,
        'status': order.status,
        'total_amount': order.total_amount,
        'item_count': order.item_count,
        'customer': order.customer.name,
        'created_at': order.created_at.isoformat(),
    })
