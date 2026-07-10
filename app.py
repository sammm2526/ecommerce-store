from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
from datetime import datetime
import os
import time
from config import Config

# 1. Initialize the Flask Application
app = Flask(__name__)
app.config.from_object(Config)

# 2. Initialize the Database Extension
db = SQLAlchemy(app)

# Helper function to check if the uploaded file has an allowed extension.
def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ==========================================================================
# CONTEXT PROCESSORS (Injects variables globally into all Jinja2 templates)
# ==========================================================================
@app.context_processor
def inject_cart_count():
    """
    Context Processor to compute the total quantity of items in the user's cart.
    This lets us display 'Cart (X)' in the navigation bar on every page dynamically.
    """
    if 'user_id' in session:
        # Sum the 'quantity' column for the current logged-in user
        total_items = db.session.query(db.func.sum(Cart.quantity)).filter_by(user_id=session['user_id']).scalar()
        return dict(cart_count=total_items or 0)
    return dict(cart_count=0)


# ==========================================================================
# DATABASE MODELS
# ==========================================================================

class User(db.Model):
    """User Model representing registered users and admin accounts"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')


class Product(db.Model):
    """Product Model representing inventory items in the store"""
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float, nullable=False)
    image_url = db.Column(db.String(255), nullable=False, default='images/product.png')
    stock = db.Column(db.Integer, nullable=False, default=0)
    category = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Cart(db.Model):
    """
    Cart Model represents the 'carts' table.
    Acts as an association table linking a User and a Product with a specific quantity.
    """
    __tablename__ = 'carts'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # user_id: Foreign key linking to the User who owns this cart item
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # product_id: Foreign key linking to the Product added to the cart
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    
    # quantity: Number of items the user wants to buy (must be >= 1)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    
    # created_at: Timestamp when item was first added to cart
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships (helps fetch user and product attributes easily in template loops)
    user = db.relationship('User', backref=db.backref('cart_items', lazy=True, cascade="all, delete-orphan"))
    product = db.relationship('Product', backref=db.backref('cart_entries', lazy=True))


class Order(db.Model):
    """
    Order Model represents the 'orders' table.
    Stores metadata for complete purchases, including pricing summaries and shipping parameters.
    """
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # user_id: Foreign key linking to the customer who placed the order
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # total_amount: Grand total of the invoice (subtotal + tax)
    total_amount = db.Column(db.Float, nullable=False)
    
    # order_status: Current tracking status (Pending, Processing, Shipped, Delivered, Cancelled)
    order_status = db.Column(db.String(50), nullable=False, default='Pending')
    
    # Shipping details collected during checkout
    full_name = db.Column(db.String(100), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False)
    shipping_address = db.Column(db.Text, nullable=False)
    city = db.Column(db.String(50), nullable=False)
    state = db.Column(db.String(50), nullable=False)
    pin_code = db.Column(db.String(10), nullable=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    user = db.relationship('User', backref=db.backref('orders_placed', lazy=True))


class OrderItem(db.Model):
    """
    OrderItem Model represents the 'order_items' table.
    Stores the specific line items of a placed order, freezing the item's purchase price.
    """
    __tablename__ = 'order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # order_id: Foreign key linking to the parent Order record
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    
    # product_id: Foreign key linking to the Product purchased
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    
    # quantity: Quantity purchased of this item
    quantity = db.Column(db.Integer, nullable=False)
    
    # price: Cost per unit at the time of order (ensures historical accuracy if admin edits price later)
    price = db.Column(db.Float, nullable=False)

    # Relationships
    order = db.relationship('Order', backref=db.backref('items', lazy=True, cascade="all, delete-orphan"))
    product = db.relationship('Product', backref=db.backref('ordered_entries', lazy=True))


# ==========================================================================
# AUTHENTICATION & ROLE PROTECT DECORATORS
# ==========================================================================

def login_required(f):
    """Restricts route access to logged-in users only"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please login to access this page.", "warning")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Restricts route access to administrators only"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please login to access this page.", "warning")
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash("Access denied. Admin privileges required.", "danger")
            return redirect(url_for('products'))
        return f(*args, **kwargs)
    return decorated_function


# ==========================================================================
# BASE USER ROUTE DEFINITIONS
# ==========================================================================

@app.route('/')
def home():
    """Homepage"""
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Signup Page"""
    if request.method == 'POST':
        fullname = request.form.get('fullname')
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if not fullname or not username or not email or not password or not confirm_password:
            flash("All fields are required.", "warning")
            return redirect(url_for('register'))

        if password != confirm_password:
            flash("Passwords do not match.", "warning")
            return redirect(url_for('register'))

        existing_username = User.query.filter_by(username=username).first()
        existing_email = User.query.filter_by(email=email).first()
        
        if existing_username or existing_email:
            flash("User Already Exists.", "warning")
            return redirect(url_for('register'))

        user_count = User.query.count()
        role = 'admin' if user_count == 0 else 'user'
        hashed_pw = generate_password_hash(password)

        new_user = User(
            full_name=fullname,
            username=username,
            email=email,
            password=hashed_pw,
            role=role
        )
        
        db.session.add(new_user)
        db.session.commit()

        flash("Registration Successful. Please Login.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login Page"""
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        if not email or not password:
            flash("All fields are required.", "warning")
            return redirect(url_for('login'))

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role

            flash("Login Successful.", "success")

            if user.role == 'admin':
                return redirect(url_for('admin'))
            else:
                return redirect(url_for('products'))
        else:
            flash("Invalid Password.", "danger")
            return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/logout')
def logout():
    """Clears Session and Logs out"""
    session.clear()
    flash("Logged Out Successfully.", "success")
    return redirect(url_for('home'))


# ==========================================================================
# PRODUCT MANAGEMENT ROUTES (CRUD)
# ==========================================================================

@app.route('/products')
@login_required
def products():
    """Product Catalog Search and Sort log"""
    search_query = request.args.get('search', '').strip()
    sort_option = request.args.get('sort', '').strip()

    query = Product.query

    if search_query:
        query = query.filter(
            (Product.name.like(f"%{search_query}%")) | 
            (Product.category.like(f"%{search_query}%"))
        )

    if sort_option == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort_option == 'price_desc':
        query = query.order_by(Product.price.desc())
    elif sort_option == 'name_asc':
        query = query.order_by(Product.name.asc())
    else:
        query = query.order_by(Product.created_at.desc())

    all_products = query.all()

    return render_template(
        'products.html', 
        products=all_products, 
        search=search_query, 
        sort=sort_option
    )


@app.route('/add-product', methods=['GET', 'POST'])
@admin_required
def add_product():
    """Add Item (Admin Only)"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        category = request.form.get('category', '').strip()
        price_str = request.form.get('price', '').strip()
        stock_str = request.form.get('stock', '').strip()
        image_url = request.form.get('image_url', '').strip()
        description = request.form.get('description', '').strip()
        image_file = request.files.get('image_file')

        if not name or not category or not price_str or not stock_str or not description:
            flash("Validation Error: All fields except image are required.", "danger")
            return render_template('add_product.html')

        if len(name) < 3:
            flash("Validation Error: Product name must be at least 3 characters long.", "danger")
            return render_template('add_product.html')

        if len(description) < 20:
            flash("Validation Error: Description must be at least 20 characters long.", "danger")
            return render_template('add_product.html')

        try:
            price = float(price_str)
            if price <= 0:
                flash("Validation Error: Price must be greater than $0.", "danger")
                return render_template('add_product.html')
        except ValueError:
            flash("Validation Error: Price must be a valid number.", "danger")
            return render_template('add_product.html')

        try:
            stock = int(stock_str)
            if stock < 0:
                flash("Validation Error: Stock cannot be negative.", "danger")
                return render_template('add_product.html')
        except ValueError:
            flash("Validation Error: Stock must be a valid whole number.", "danger")
            return render_template('add_product.html')

        final_image_path = 'images/product.png'

        if image_file and image_file.filename != '':
            if allowed_file(image_file.filename):
                original_filename = secure_filename(image_file.filename)
                unique_filename = f"{int(time.time())}_{original_filename}"
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                image_file.save(save_path)
                final_image_path = f"images/products/{unique_filename}"
            else:
                flash("Validation Error: Allowed image formats are PNG, JPG, JPEG, GIF, and WEBP.", "danger")
                return render_template('add_product.html')
        elif image_url:
            final_image_path = image_url

        new_product = Product(
            name=name,
            description=description,
            price=price,
            image_url=final_image_path,
            stock=stock,
            category=category
        )
        
        db.session.add(new_product)
        db.session.commit()

        flash("Product Added Successfully.", "success")
        return redirect(url_for('products'))

    return render_template('add_product.html')


@app.route('/edit-product/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_product(id):
    """Edit Item (Admin Only)"""
    product = Product.query.get_or_404(id)

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        category = request.form.get('category', '').strip()
        price_str = request.form.get('price', '').strip()
        stock_str = request.form.get('stock', '').strip()
        image_url = request.form.get('image_url', '').strip()
        description = request.form.get('description', '').strip()
        image_file = request.files.get('image_file')

        if not name or not category or not price_str or not stock_str or not description:
            flash("Validation Error: All fields except image are required.", "danger")
            return render_template('edit_product.html', product=product)

        if len(name) < 3:
            flash("Validation Error: Product name must be at least 3 characters long.", "danger")
            return render_template('edit_product.html', product=product)

        if len(description) < 20:
            flash("Validation Error: Description must be at least 20 characters long.", "danger")
            return render_template('edit_product.html', product=product)

        try:
            price = float(price_str)
            if price <= 0:
                flash("Validation Error: Price must be greater than $0.", "danger")
                return render_template('edit_product.html', product=product)
        except ValueError:
            flash("Validation Error: Price must be a valid number.", "danger")
            return render_template('edit_product.html', product=product)

        try:
            stock = int(stock_str)
            if stock < 0:
                flash("Validation Error: Stock cannot be negative.", "danger")
                return render_template('edit_product.html', product=product)
        except ValueError:
            flash("Validation Error: Stock must be a valid whole number.", "danger")
            return render_template('edit_product.html', product=product)

        if image_file and image_file.filename != '':
            if allowed_file(image_file.filename):
                if product.image_url.startswith('images/products/'):
                    old_path = os.path.join(app.config['UPLOAD_FOLDER'], os.path.basename(product.image_url))
                    if os.path.exists(old_path):
                        try:
                            os.remove(old_path)
                        except OSError:
                            pass
                
                unique_filename = f"{int(time.time())}_{secure_filename(image_file.filename)}"
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                image_file.save(save_path)
                
                product.image_url = f"images/products/{unique_filename}"
            else:
                flash("Validation Error: Allowed image formats are PNG, JPG, JPEG, GIF, and WEBP.", "danger")
                return render_template('edit_product.html', product=product)
        elif image_url:
            if image_url != product.image_url and product.image_url.startswith('images/products/'):
                old_path = os.path.join(app.config['UPLOAD_FOLDER'], os.path.basename(product.image_url))
                if os.path.exists(old_path):
                    try:
                        os.remove(old_path)
                    except OSError:
                        pass
            
            product.image_url = image_url

        product.name = name
        product.category = category
        product.price = price
        product.stock = stock
        product.description = description
        
        db.session.commit()

        flash("Product Updated Successfully.", "success")
        return redirect(url_for('products'))

    return render_template('edit_product.html', product=product)


@app.route('/delete-product/<int:id>')
@admin_required
def delete_product(id):
    """Delete Item (Admin Only)"""
    product = Product.query.get_or_404(id)

    if product.image_url.startswith('images/products/'):
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], os.path.basename(product.image_url))
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

    db.session.delete(product)
    db.session.commit()

    flash("Product Deleted Successfully.", "success")
    return redirect(url_for('products'))


@app.route('/product/<int:id>')
@login_required
def product_details(id):
    """View details of a single product"""
    product = Product.query.get_or_404(id)
    return render_template('product_details.html', product=product)


# ==========================================================================
# SHOPPING CART SYSTEM
# ==========================================================================

@app.route('/cart')
@login_required
def cart():
    """
    Renders the Customer's Shopping Cart page.
    Queries active Cart rows, computes Subtotal, Tax (5%), and Grand Total.
    """
    user_id = session['user_id']
    cart_items = Cart.query.filter_by(user_id=user_id).all()

    # Calculate monetary summaries
    subtotal = 0
    for item in cart_items:
        subtotal += item.product.price * item.quantity
    
    tax = subtotal * 0.05
    grand_total = subtotal + tax

    return render_template(
        'cart.html', 
        cart_items=cart_items, 
        subtotal=subtotal, 
        tax=tax, 
        grand_total=grand_total
    )


@app.route('/add-to-cart/<int:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    """
    Adds a Product to the logged-in user's cart.
    1. Checks if the item is out of stock.
    2. Checks if user already has it in cart; updates quantity or inserts a new row.
    3. Prevents user from requesting more quantity than available inventory stock.
    """
    product = Product.query.get_or_404(product_id)
    user_id = session['user_id']

    # Validation: Prevent adding if stock is 0
    if product.stock <= 0:
        flash("Out of Stock: This product is currently unavailable.", "danger")
        return redirect(request.referrer or url_for('products'))

    # Check if item exists in user's cart
    cart_item = Cart.query.filter_by(user_id=user_id, product_id=product_id).first()

    if cart_item:
        # Check stock limits
        if cart_item.quantity + 1 > product.stock:
            flash(f"Out of Stock: Cannot add more items. Only {product.stock} units available in stock.", "warning")
        else:
            cart_item.quantity += 1
            db.session.commit()
            flash("Added to Cart: Quantity updated.", "success")
    else:
        # Create new cart row
        new_cart_item = Cart(user_id=user_id, product_id=product_id, quantity=1)
        db.session.add(new_cart_item)
        db.session.commit()
        flash("Added to Cart.", "success")

    return redirect(request.referrer or url_for('products'))


@app.route('/update-cart/<int:cart_id>', methods=['POST'])
@login_required
def update_cart(cart_id):
    """
    Increments or Decrements a cart item's quantity.
    Checks parameters `action` sent by the form:
    - 'increase': Increments quantity up to the product's maximum available stock.
    - 'decrease': Decrements quantity down. If quantity falls below 1, removes the item from database.
    """
    cart_item = Cart.query.get_or_404(cart_id)
    
    # Safety Check: Verify current user owns this cart entry
    if cart_item.user_id != session['user_id']:
        flash("Access Denied: Unauthorized operation.", "danger")
        return redirect(url_for('cart'))

    action = request.form.get('action')

    if action == 'increase':
        # Check available stock
        if cart_item.quantity + 1 > cart_item.product.stock:
            flash(f"Out of Stock: Only {cart_item.product.stock} units available.", "warning")
        else:
            cart_item.quantity += 1
            db.session.commit()
            flash("Quantity Updated.", "success")
            
    elif action == 'decrease':
        if cart_item.quantity - 1 < 1:
            # Remove item if quantity falls to zero
            db.session.delete(cart_item)
            db.session.commit()
            flash("Item Removed.", "success")
        else:
            cart_item.quantity -= 1
            db.session.commit()
            flash("Quantity Updated.", "success")

    return redirect(url_for('cart'))


@app.route('/remove-from-cart/<int:cart_id>')
@login_required
def remove_from_cart(cart_id):
    """Deletes an item from the user's shopping cart"""
    cart_item = Cart.query.get_or_404(cart_id)

    # Safety Check
    if cart_item.user_id != session['user_id']:
        flash("Access Denied: Unauthorized operation.", "danger")
        return redirect(url_for('cart'))

    db.session.delete(cart_item)
    db.session.commit()

    flash("Item Removed.", "success")
    return redirect(url_for('cart'))


# ==========================================================================
# CHECKOUT & ORDER PLACEMENT
# ==========================================================================

@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    """
    Checkout Route.
    GET: Displays shipping form and order totals summary.
    POST: Validates inputs, checks final stock counts, compiles Order & OrderItem rows,
          deducts product stock, and flushes the shopping cart.
    """
    user_id = session['user_id']
    cart_items = Cart.query.filter_by(user_id=user_id).all()

    # Validation: Prevent checkout if cart is empty
    if not cart_items:
        flash("Checkout: Your cart is empty. Add products before checking out.", "warning")
        return redirect(url_for('cart'))

    # Calculate monetary summaries
    subtotal = sum(item.product.price * item.quantity for item in cart_items)
    tax = subtotal * 0.05
    grand_total = subtotal + tax

    if request.method == 'POST':
        # Collect shipping parameters
        fullname = request.form.get('fullname', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        city = request.form.get('city', '').strip()
        state = request.form.get('state', '').strip()
        pincode = request.form.get('pincode', '').strip()

        # Validation: Verify all inputs are entered
        if not fullname or not phone or not address or not city or not state or not pincode:
            flash("Validation Error: All shipping fields are required.", "danger")
            return render_template(
                'checkout.html', 
                cart_items=cart_items, 
                subtotal=subtotal, 
                tax=tax, 
                grand_total=grand_total
            )

        # Validation: Double check inventory stock levels before executing purchase transaction
        for item in cart_items:
            if item.product.stock < item.quantity:
                flash(f"Order Cancelled: '{item.product.name}' does not have enough stock. (Available: {item.product.stock})", "danger")
                return redirect(url_for('cart'))

        # 1. Create Parent Order Record
        new_order = Order(
            user_id=user_id,
            total_amount=grand_total,
            order_status='Pending',
            full_name=fullname,
            phone_number=phone,
            shipping_address=address,
            city=city,
            state=state,
            pin_code=pincode
        )
        db.session.add(new_order)
        db.session.commit()  # Committing generates new_order.id

        # 2. Compile Order Items, Deduct Stock, and Clear Cart
        for item in cart_items:
            # Create OrderItem entry
            order_item = OrderItem(
                order_id=new_order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                price=item.product.price  # freeze current price
            )
            db.session.add(order_item)

            # Deduct inventory stock levels
            item.product.stock -= item.quantity

            # Remove row from user's shopping cart
            db.session.delete(item)

        # Commit transaction
        db.session.commit()

        flash("Order Placed Successfully.", "success")
        return redirect(url_for('orders'))

    return render_template(
        'checkout.html', 
        cart_items=cart_items, 
        subtotal=subtotal, 
        tax=tax, 
        grand_total=grand_total
    )


# ==========================================================================
# ORDER HISTORY
# ==========================================================================

@app.route('/orders')
@login_required
def orders():
    """Displays order history logs for the current logged-in customer"""
    user_id = session['user_id']
    user_orders = Order.query.filter_by(user_id=user_id).order_by(Order.created_at.desc()).all()
    return render_template('orders.html', orders=user_orders)


@app.route('/order/<int:id>')
@login_required
def order_details(id):
    """
    Displays the details and lines items of a specific Order.
    Ensures that only the order owner or an Admin can view the receipt.
    """
    order = Order.query.get_or_404(id)

    # Protection: Restrict viewing to order creator or administrator
    if order.user_id != session['user_id'] and session.get('role') != 'admin':
        flash("Access Denied: Unauthorized request.", "danger")
        return redirect(url_for('orders'))

    return render_template('order_details.html', order=order)


# ==========================================================================
# ADMIN ORDER PANEL
# ==========================================================================

@app.route('/admin/orders')
@admin_required
def admin_orders():
    """Displays all placed orders in the store for Admin status changes"""
    all_orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin_orders.html', orders=all_orders)


@app.route('/admin/update-order-status/<int:order_id>', methods=['POST'])
@admin_required
def update_order_status(order_id):
    """
    Handles Order Status updates submitted by the administrator.
    Status choices: Pending, Processing, Shipped, Delivered, Cancelled.
    """
    order = Order.query.get_or_404(order_id)
    new_status = request.form.get('status')

    ALLOWED_STATUSES = {'Pending', 'Processing', 'Shipped', 'Delivered', 'Cancelled'}
    
    if new_status in ALLOWED_STATUSES:
        order.order_status = new_status
        db.session.commit()
        flash("Order status updated successfully.", "success")
    else:
        flash("Error: Invalid status selected.", "danger")

    return redirect(url_for('admin_orders'))


@app.route('/admin')
@admin_required
def admin():
    """Admin Dashboard statistics card counter"""
    total_products = Product.query.count()
    total_users = User.query.filter_by(role='user').count()
    total_admins = User.query.filter_by(role='admin').count()

    return render_template(
        'admin.html', 
        total_products=total_products, 
        total_users=total_users, 
        total_admins=total_admins
    )


# 4. Start the Application Server
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("✅ Database tables created successfully!")

    app.run(debug=True)
