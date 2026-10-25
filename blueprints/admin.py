import os
import uuid
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from extensions import db
from models import Product, User, Order

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user.is_admin:
            flash('Akses ditolak. Halaman ini hanya untuk admin.', 'error')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return wrapper


def allowed_file(filename):
    return ('.' in filename and
            filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS'])


def save_image(file):
    """Save uploaded image, return filename or None."""
    if not file or file.filename == '':
        return None
    if not allowed_file(file.filename):
        return None
    ext = file.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    return filename


@admin_bp.route('/')
@admin_required
def dashboard():
    total_products = Product.query.count()
    total_stock = db.session.query(db.func.sum(Product.stock)).scalar() or 0
    total_users = User.query.filter_by(role='user').count()
    total_orders = Order.query.count()
    recent_products = Product.query.order_by(Product.created_at.desc()).limit(5).all()
    return render_template('admin/dashboard.html',
                           total_products=total_products,
                           total_stock=total_stock,
                           total_users=total_users,
                           total_orders=total_orders,
                           recent_products=recent_products)


@admin_bp.route('/products')
@admin_required
def products():
    items = Product.query.order_by(Product.created_at.desc()).all()
    return render_template('admin/products.html', products=items)


@admin_bp.route('/product/add', methods=['GET', 'POST'])
@admin_required
def product_add():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        price_idr = request.form.get('price_idr', type=float) or 0
        price_usd = request.form.get('price_usd', type=float) or 0
        stock = request.form.get('stock', type=int) or 0
        image = request.files.get('image')

        if not name or not category:
            flash('Nama dan kategori wajib diisi.', 'error')
            return redirect(url_for('admin.product_add'))

        image_filename = save_image(image) or 'placeholder.jpg'

        product = Product(
            name=name, category=category, description=description,
            price_idr=price_idr, price_usd=price_usd, stock=stock,
            image_url=image_filename
        )
        db.session.add(product)
        db.session.commit()
        flash(f'Produk "{name}" berhasil ditambahkan.', 'success')
        return redirect(url_for('admin.products'))

    return render_template('admin/product_form.html', product=None)


@admin_bp.route('/product/edit/<int:product_id>', methods=['GET', 'POST'])
@admin_required
def product_edit(product_id):
    product = Product.query.get_or_404(product_id)

    if request.method == 'POST':
        product.name = request.form.get('name', product.name).strip()
        product.category = request.form.get('category', product.category).strip()
        product.description = request.form.get('description', '').strip()
        product.price_idr = request.form.get('price_idr', type=float) or product.price_idr
        product.price_usd = request.form.get('price_usd', type=float) or product.price_usd
        product.stock = request.form.get('stock', type=int) or product.stock

        image = request.files.get('image')
        new_image = save_image(image)
        if new_image:
            product.image_url = new_image

        db.session.commit()
        flash(f'Produk "{product.name}" berhasil diperbarui.', 'success')
        return redirect(url_for('admin.products'))

    return render_template('admin/product_form.html', product=product)


@admin_bp.route('/product/delete/<int:product_id>', methods=['POST'])
@admin_required
def product_delete(product_id):
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash('Produk berhasil dihapus.', 'success')
    return redirect(url_for('admin.products'))


@admin_bp.route('/users')
@admin_required
def users():
    all_users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=all_users)