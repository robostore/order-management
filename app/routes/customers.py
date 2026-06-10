from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required

from app.models import Customer, Order, db

customers_bp = Blueprint('customers', __name__)


@customers_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()

    query = Customer.query
    if search:
        query = query.filter(
            db.or_(
                Customer.name.ilike(f'%{search}%'),
                Customer.phone.ilike(f'%{search}%'),
                Customer.city.ilike(f'%{search}%'),
            )
        )

    customers = query.order_by(Customer.name).paginate(
        page=page, per_page=30, error_out=False
    )
    return render_template('customers/index.html', customers=customers, search=search)


@customers_bp.route('/new', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()

        existing = Customer.query.filter_by(phone=phone).first()
        if existing:
            flash(f'Customer with phone {phone} already exists.', 'warning')
            return redirect(url_for('customers.detail', customer_id=existing.id))

        customer = Customer(
            name=request.form.get('name', '').strip(),
            phone=phone,
            alt_phone=request.form.get('alt_phone', '').strip() or None,
            address=request.form.get('address', '').strip() or None,
            city=request.form.get('city', '').strip() or None,
            state=request.form.get('state', '').strip() or None,
            pincode=request.form.get('pincode', '').strip() or None,
            gst_number=request.form.get('gst_number', '').strip() or None,
            notes=request.form.get('notes', '').strip() or None,
        )
        db.session.add(customer)
        db.session.commit()

        flash(f'Customer {customer.name} added!', 'success')
        return redirect(url_for('customers.detail', customer_id=customer.id))

    return render_template('customers/create.html')


@customers_bp.route('/<int:customer_id>')
@login_required
def detail(customer_id):
    customer = db.session.get(Customer, customer_id)
    if not customer:
        flash('Customer not found.', 'danger')
        return redirect(url_for('customers.index'))

    orders = (Order.query.filter_by(customer_id=customer.id)
              .order_by(Order.created_at.desc()).limit(20).all())
    return render_template('customers/detail.html', customer=customer, orders=orders)


@customers_bp.route('/<int:customer_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(customer_id):
    customer = db.session.get(Customer, customer_id)
    if not customer:
        flash('Customer not found.', 'danger')
        return redirect(url_for('customers.index'))

    if request.method == 'POST':
        customer.name = request.form.get('name', '').strip()
        customer.phone = request.form.get('phone', '').strip()
        customer.alt_phone = request.form.get('alt_phone', '').strip() or None
        customer.address = request.form.get('address', '').strip() or None
        customer.city = request.form.get('city', '').strip() or None
        customer.state = request.form.get('state', '').strip() or None
        customer.pincode = request.form.get('pincode', '').strip() or None
        customer.gst_number = request.form.get('gst_number', '').strip() or None
        customer.notes = request.form.get('notes', '').strip() or None
        db.session.commit()

        flash(f'Customer {customer.name} updated.', 'success')
        return redirect(url_for('customers.detail', customer_id=customer.id))

    return render_template('customers/edit.html', customer=customer)
