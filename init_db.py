from app import create_app
from extensions import db
from models import User, Product

app = create_app()

with app.app_context():
    db.create_all()

    # Create admin
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', email='admin@kotomono.idn', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)

    # Sample products
    if Product.query.count() == 0:
        samples = [
            Product(name='Oversized Tee "Urban Jakarta"', category='T-Shirt',
                    description='Kaos oversized premium cotton 24s dengan sablon plastisol.',
                    price_idr=189000, price_usd=12.5, stock=25,
                    image_url='placeholder.jpg'),
            Product(name='Heavy Hoodie "Midnight"', category='Hoodie',
                    description='Hoodie fleece 320gsm, unisex fit, dengan bordir logo.',
                    price_idr=349000, price_usd=23.0, stock=15,
                    image_url='placeholder.jpg'),
            Product(name='Zipper Hoodie "Street Code"', category='Zipper Hoodie',
                    description='Zipper hoodie dengan material fleece tebal dan kantong kanguru.',
                    price_idr=399000, price_usd=26.5, stock=0,
                    image_url='placeholder.jpg'),
        ]
        db.session.add_all(samples)

    db.session.commit()
    print('✅ Database initialized. Admin: admin / admin123')