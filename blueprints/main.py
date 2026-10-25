from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_required, current_user
from extensions import db
from models import Product, Order, OrderItem

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    featured = Product.query.order_by(Product.created_at.desc()).limit(6).all()
    return render_template('index.html', featured=featured)


@main_bp.route('/catalog')
def catalog():
    category = request.args.get('category', 'all')
    query = Product.query
    if category in ('T-Shirt', 'Hoodie', 'Zipper Hoodie'):
        query = query.filter_by(category=category)
    products = query.order_by(Product.created_at.desc()).all()
    return render_template('catalog.html', products=products, active_category=category)


@main_bp.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('product_detail.html', product=product)


def get_cart():
    return session.get('cart', {})

def save_cart(cart):
    session['cart'] = cart
    session.modified = True


@main_bp.route('/cart')
@login_required
def cart():
    cart = get_cart()
    items = []
    total_idr = total_usd = 0.0
    for pid, qty in cart.items():
        product = Product.query.get(int(pid))
        if product:
            subtotal_idr = product.price_idr * qty
            subtotal_usd = product.price_usd * qty
            total_idr += subtotal_idr
            total_usd += subtotal_usd
            items.append({'product': product, 'qty': qty,
                          'subtotal_idr': subtotal_idr, 'subtotal_usd': subtotal_usd})
    return render_template('cart.html', items=items, total_idr=total_idr, total_usd=total_usd)


@main_bp.route('/cart/add/<int:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    if product.stock <= 0:
        flash('Produk sedang habis.', 'error')
        return redirect(url_for('main.product_detail', product_id=product_id))

    cart = get_cart()
    current_qty = cart.get(str(product_id), 0)
    if current_qty >= product.stock:
        flash('Jumlah melebihi stok tersedia.', 'warning')
        return redirect(url_for('main.cart'))

    cart[str(product_id)] = current_qty + 1
    save_cart(cart)
    flash(f'"{product.name}" ditambahkan ke keranjang.', 'success')
    return redirect(url_for('main.cart'))


@main_bp.route('/cart/update/<int:product_id>', methods=['POST'])
@login_required
def update_cart(product_id):
    qty = request.form.get('qty', type=int)
    cart = get_cart()
    product = Product.query.get_or_404(product_id)

    if qty is None or qty <= 0:
        cart.pop(str(product_id), None)
    elif qty > product.stock:
        flash('Jumlah melebihi stok.', 'warning')
        return redirect(url_for('main.cart'))
    else:
        cart[str(product_id)] = qty

    save_cart(cart)
    return redirect(url_for('main.cart'))


@main_bp.route('/cart/remove/<int:product_id>', methods=['POST'])
@login_required
def remove_from_cart(product_id):
    cart = get_cart()
    cart.pop(str(product_id), None)
    save_cart(cart)
    flash('Item dihapus dari keranjang.', 'success')
    return redirect(url_for('main.cart'))


@main_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    if current_user.is_admin:
        flash('Admin tidak bisa melakukan checkout.', 'error')
        return redirect(url_for('admin.dashboard'))

    cart = get_cart()
    if not cart:
        flash('Keranjang kamu masih kosong.', 'warning')
        return redirect(url_for('main.cart'))

    items = []
    total_idr = total_usd = 0.0
    for pid, qty in cart.items():
        product = Product.query.get(int(pid))
        if product:
            total_idr += product.price_idr * qty
            total_usd += product.price_usd * qty
            items.append({'product': product, 'qty': qty})

    if request.method == 'POST':
        order = Order(user_id=current_user.id, total_idr=total_idr,
                      total_usd=total_usd, status='paid')
        db.session.add(order)
        db.session.flush()

        for item in items:
            product = item['product']
            if product.stock < item['qty']:
                db.session.rollback()
                flash(f'Stok "{product.name}" tidak cukup.', 'error')
                return redirect(url_for('main.cart'))

            db.session.add(OrderItem(
                order_id=order.id, product_id=product.id,
                quantity=item['qty'],
                price_idr=product.price_idr, price_usd=product.price_usd
            ))
            product.stock -= item['qty']

        db.session.commit()
        session['cart'] = {}
        flash(f'Pesanan #{order.id} berhasil dibuat. Terima kasih!', 'success')
        return redirect(url_for('main.index'))

    return render_template('checkout.html', items=items, total_idr=total_idr, total_usd=total_usd)