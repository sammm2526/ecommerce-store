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
# We extract the file extension (after the last dot) and check it against the list.
def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ==========================================================================
# DATABASE MODELS
# ==========================================================================

class User(db.Model):
    """
    User Model represents the 'users' table in the MySQL database.
    Stores login info, names, passwords, and permission roles.
    """
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')


class Product(db.Model):
    """
    Product Model represents the 'products' table in the MySQL database.
    Stores catalog information like product description, pricing, inventory stock, and categories.
    """
    __tablename__ = 'products'
    
    # id: Unique identifying ID for the product (Primary Key)
    id = db.Column(db.Integer, primary_key=True)
    
    # name: Name of the item (String, unique constraints can be added, but not strictly required)
    name = db.Column(db.String(150), nullable=False)
    
    # description: Long detailed text explaining the features of the item
    description = db.Column(db.Text, nullable=False)
    
    # price: Selling cost (represented as Float, must be strictly greater than 0)
    price = db.Column(db.Float, nullable=False)
    
    # image_url: Path to the image file (can either point to local uploads or external URLs)
    image_url = db.Column(db.String(255), nullable=False, default='images/product.png')
    
    # stock: Quantity currently available in store inventory (must be >= 0)
    stock = db.Column(db.Integer, nullable=False, default=0)
    
    # category: Product type groupings (e.g., Electronics, Fashion, Home)
    category = db.Column(db.String(100), nullable=False)
    
    # created_at: Record generation timestamp (defaults to the current system time)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ==========================================================================
# AUTHENTICATION & ROLE PROTECT DECORATORS
# ==========================================================================

def login_required(f):
    """
    Decorator to restrict access to logged-in users only.
    Redirects unauthenticated users to `/login`.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please login to access this page.", "warning")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """
    Decorator to restrict access to Administrators only.
    Redirects normal users back to the products catalog with an access error.
    """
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
# ROUTE DEFINITIONS
# ==========================================================================

@app.route('/')
def home():
    """Home Page - unprotected entry page"""
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Registration endpoint for creating new accounts"""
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
    """Login endpoint for authenticating users"""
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
    """Clears sessions and logs out users"""
    session.clear()
    flash("Logged Out Successfully.", "success")
    return redirect(url_for('home'))


# ==========================================================================
# PRODUCT MANAGEMENT ROUTES (CRUD)
# ==========================================================================

@app.route('/products')
@login_required
def products():
    """
    Display Product Catalog (protected).
    Supports:
    - Search: filters products by name or category matching query parameter 'search'.
    - Sorting: sorts products by Name (A-Z), Price Ascending, or Price Descending.
    """
    search_query = request.args.get('search', '').strip()
    sort_option = request.args.get('sort', '').strip()

    # Base query for all products
    query = Product.query

    # 1. Search filter: Checks if search text matches product name or category
    if search_query:
        query = query.filter(
            (Product.name.like(f"%{search_query}%")) | 
            (Product.category.like(f"%{search_query}%"))
        )

    # 2. Sorting filter: Re-orders results based on selection
    if sort_option == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort_option == 'price_desc':
        query = query.order_by(Product.price.desc())
    elif sort_option == 'name_asc':
        query = query.order_by(Product.name.asc())
    else:
        # Default sort: Show recently added products first
        query = query.order_by(Product.created_at.desc())

    # Run query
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
    """
    Add New Product (Admin Only).
    GET: Renders creation form.
    POST: Validates inputs, handles image files/urls, and saves details.
    """
    if request.method == 'POST':
        # Retrieve form data
        name = request.form.get('name', '').strip()
        category = request.form.get('category', '').strip()
        price_str = request.form.get('price', '').strip()
        stock_str = request.form.get('stock', '').strip()
        image_url = request.form.get('image_url', '').strip()
        description = request.form.get('description', '').strip()

        # Retrieve file upload if available
        image_file = request.files.get('image_file')

        # --- VALIDATION CHECKS ---
        # 1. Ensure required fields are not empty
        if not name or not category or not price_str or not stock_str or not description:
            flash("Validation Error: All fields except image are required.", "danger")
            return render_template('add_product.html')

        # 2. Validate product name length (minimum 3 characters)
        if len(name) < 3:
            flash("Validation Error: Product name must be at least 3 characters long.", "danger")
            return render_template('add_product.html')

        # 3. Validate description length (minimum 20 characters)
        if len(description) < 20:
            flash("Validation Error: Description must be at least 20 characters long.", "danger")
            return render_template('add_product.html')

        # 4. Validate Price: must be a positive float greater than 0
        try:
            price = float(price_str)
            if price <= 0:
                flash("Validation Error: Price must be greater than $0.", "danger")
                return render_template('add_product.html')
        except ValueError:
            flash("Validation Error: Price must be a valid number.", "danger")
            return render_template('add_product.html')

        # 5. Validate Stock: must be a non-negative integer
        try:
            stock = int(stock_str)
            if stock < 0:
                flash("Validation Error: Stock cannot be negative.", "danger")
                return render_template('add_product.html')
        except ValueError:
            flash("Validation Error: Stock must be a valid whole number.", "danger")
            return render_template('add_product.html')

        # --- IMAGE FILE HANDLING ---
        final_image_path = 'images/product.png'  # Default fallback placeholder

        # If a file was uploaded by the user
        if image_file and image_file.filename != '':
            if allowed_file(image_file.filename):
                # Secure the filename against directory traversal exploits
                original_filename = secure_filename(image_file.filename)
                # Prefix with a unique timestamp to prevent overwriting identical filenames
                unique_filename = f"{int(time.time())}_{original_filename}"
                
                # Make sure the upload folder exists
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                
                # Save the file on the server disk
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                image_file.save(save_path)
                
                # Set database link relative path
                final_image_path = f"images/products/{unique_filename}"
            else:
                flash("Validation Error: Allowed image formats are PNG, JPG, JPEG, GIF, and WEBP.", "danger")
                return render_template('add_product.html')
        # If no file upload, check if they typed a URL link
        elif image_url:
            final_image_path = image_url

        # Create and Save record to MySQL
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
    """
    Edit Existing Product (Admin Only).
    GET: Pre-populates the edit form with current item details.
    POST: Processes edits, handles updated file uploads, and saves modifications.
    """
    product = Product.query.get_or_404(id)

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        category = request.form.get('category', '').strip()
        price_str = request.form.get('price', '').strip()
        stock_str = request.form.get('stock', '').strip()
        image_url = request.form.get('image_url', '').strip()
        description = request.form.get('description', '').strip()
        image_file = request.files.get('image_file')

        # --- VALIDATION CHECKS ---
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

        # --- IMAGE FILE UPDATE HANDLING ---
        # If user uploaded a new image file, replace the old one
        if image_file and image_file.filename != '':
            if allowed_file(image_file.filename):
                # If old image was an uploaded file, delete it to save space
                if product.image_url.startswith('images/products/'):
                    old_path = os.path.join(
                        app.config['UPLOAD_FOLDER'], 
                        os.path.basename(product.image_url)
                    )
                    if os.path.exists(old_path):
                        try:
                            os.remove(old_path)
                        except OSError:
                            pass # Silently fail if file is locked or missing
                
                # Save new file
                unique_filename = f"{int(time.time())}_{secure_filename(image_file.filename)}"
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                image_file.save(save_path)
                
                product.image_url = f"images/products/{unique_filename}"
            else:
                flash("Validation Error: Allowed image formats are PNG, JPG, JPEG, GIF, and WEBP.", "danger")
                return render_template('edit_product.html', product=product)
        # If no file was uploaded, but they changed the image URL text field
        elif image_url:
            # If they updated the URL and it was previously an uploaded file, clean up old file
            if image_url != product.image_url and product.image_url.startswith('images/products/'):
                old_path = os.path.join(
                    app.config['UPLOAD_FOLDER'], 
                    os.path.basename(product.image_url)
                )
                if os.path.exists(old_path):
                    try:
                        os.remove(old_path)
                    except OSError:
                        pass
            
            product.image_url = image_url

        # Save updates to database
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
    """
    Delete Product (Admin Only).
    Removes database record. If the image was uploaded locally, deletes it from disk.
    """
    product = Product.query.get_or_404(id)

    # Clean up locally uploaded image from the server directory
    if product.image_url.startswith('images/products/'):
        file_path = os.path.join(
            app.config['UPLOAD_FOLDER'], 
            os.path.basename(product.image_url)
        )
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

    # Delete record from database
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


@app.route('/cart')
@login_required
def cart():
    """Placeholder cart route"""
    return "Cart Page"


@app.route('/checkout')
@login_required
def checkout():
    """Placeholder checkout route"""
    return "Checkout Page"


@app.route('/dashboard')
@login_required
def dashboard():
    """Placeholder user dashboard"""
    return "Dashboard Page"


@app.route('/admin')
@admin_required
def admin():
    """
    Admin Dashboard (protected).
    Queries and displays store metrics: Total Products, Total Users, and Total Admins.
    """
    # Query database metrics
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
    # Context manager triggers automatic table compilation
    with app.app_context():
        db.create_all()
        print("✅ Database tables created successfully!")

    app.run(debug=True)
