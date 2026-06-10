import csv
import io

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required

from app.models import Category, Product, db

products_bp = Blueprint('products', __name__)


@products_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    category_id = request.args.get('category', type=int)

    query = Product.query
    if search:
        query = query.filter(
            db.or_(
                Product.sku.ilike(f'%{search}%'),
                Product.name.ilike(f'%{search}%'),
            )
        )
    if category_id:
        query = query.filter_by(category_id=category_id)

    products = query.order_by(Product.name).paginate(
        page=page, per_page=50, error_out=False
    )
    categories = Category.query.order_by(Category.name).all()
    return render_template('products/index.html',
                           products=products, categories=categories,
                           search=search, current_category=category_id)


@products_bp.route('/new', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        sku = request.form.get('sku', '').strip().upper()

        existing = Product.query.filter_by(sku=sku).first()
        if existing:
            flash(f'Product with SKU {sku} already exists.', 'warning')
            return redirect(url_for('products.edit', product_id=existing.id))

        product = Product(
            sku=sku,
            name=request.form.get('name', '').strip(),
            category_id=request.form.get('category_id', type=int),
            price=request.form.get('price', 0, type=float),
            unit=request.form.get('unit', 'pcs').strip(),
            stock=request.form.get('stock', 0, type=int),
            min_order_qty=request.form.get('min_order_qty', 1, type=int),
            description=request.form.get('description', '').strip() or None,
        )
        db.session.add(product)
        db.session.commit()

        flash(f'Product {product.sku} added!', 'success')
        return redirect(url_for('products.index'))

    categories = Category.query.order_by(Category.name).all()
    return render_template('products/create.html', categories=categories)


@products_bp.route('/<int:product_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        flash('Product not found.', 'danger')
        return redirect(url_for('products.index'))

    if request.method == 'POST':
        product.name = request.form.get('name', '').strip()
        product.category_id = request.form.get('category_id', type=int)
        product.price = request.form.get('price', 0, type=float)
        product.unit = request.form.get('unit', 'pcs').strip()
        product.stock = request.form.get('stock', 0, type=int)
        product.min_order_qty = request.form.get('min_order_qty', 1, type=int)
        product.description = request.form.get('description', '').strip() or None
        product.is_active = bool(request.form.get('is_active'))
        db.session.commit()

        flash(f'Product {product.sku} updated.', 'success')
        return redirect(url_for('products.index'))

    categories = Category.query.order_by(Category.name).all()
    return render_template('products/edit.html', product=product, categories=categories)


@products_bp.route('/import', methods=['GET', 'POST'])
@login_required
def import_csv():
    if request.method == 'POST':
        file = request.files.get('csv_file')
        if not file or not file.filename.endswith('.csv'):
            flash('Please upload a valid CSV file.', 'danger')
            return redirect(url_for('products.import_csv'))

        content = file.stream.read().decode('utf-8')
        reader = csv.DictReader(io.StringIO(content))

        added = 0
        skipped = 0
        for row in reader:
            sku = row.get('sku', '').strip().upper()
            if not sku:
                skipped += 1
                continue

            existing = Product.query.filter_by(sku=sku).first()
            if existing:
                skipped += 1
                continue

            cat_name = row.get('category', '').strip()
            category = None
            if cat_name:
                category = Category.query.filter_by(name=cat_name).first()
                if not category:
                    category = Category(name=cat_name)
                    db.session.add(category)
                    db.session.flush()

            product = Product(
                sku=sku,
                name=row.get('name', '').strip(),
                category_id=category.id if category else None,
                price=float(row.get('price', 0) or 0),
                unit=row.get('unit', 'pcs').strip() or 'pcs',
                stock=int(row.get('stock', 0) or 0),
                min_order_qty=int(row.get('min_order_qty', 1) or 1),
                description=row.get('description', '').strip() or None,
            )
            db.session.add(product)
            added += 1

        db.session.commit()
        flash(f'Import complete: {added} products added, {skipped} skipped.', 'success')
        return redirect(url_for('products.index'))

    return render_template('products/import.html')


@products_bp.route('/export')
@login_required
def export_csv():
    products = Product.query.order_by(Product.sku).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['sku', 'name', 'category', 'price', 'unit', 'stock',
                      'min_order_qty', 'description', 'active'])

    for p in products:
        writer.writerow([
            p.sku, p.name, p.category.name if p.category else '',
            p.price, p.unit, p.stock, p.min_order_qty,
            p.description or '', 'yes' if p.is_active else 'no'
        ])

    from flask import Response
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=products.csv'}
    )
