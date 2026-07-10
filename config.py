import os

# The Config class holds configuration settings for our Flask application.
# Keeping configurations in a separate file makes our codebase organized,
# secure, and easy to maintain.
class Config:
    # SECRET_KEY is used by Flask to sign session cookies and protect against 
    # Cross-Site Request Forgery (CSRF) attacks.
    # We look for a system environment variable 'SECRET_KEY' first; if it's 
    # not set, we fall back to a hardcoded placeholder string.
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'development-secret-key-change-me'

    # --- MySQL Database Configuration Placeholders ---
    # We define constants for connecting to the database server.
    # 1. DB_HOST: The location of the database server. 'localhost' means your own computer.
    DB_HOST = "localhost"
    # 2. DB_USER: The MySQL user account. By default, local MySQL installations use 'root'.
    DB_USER = "root"
    # 3. DB_PASSWORD: Password for the MySQL user. For default local installations, this is often empty.
    DB_PASSWORD = "ssss1234"
    # 4. DB_NAME: The name of our specific database for this application.
    DB_NAME = "ecommerce_db"

    # --- Flask-SQLAlchemy Configuration ---
    # The SQLALCHEMY_DATABASE_URI is the connection string Flask-SQLAlchemy uses 
    # to find and talk to our database.
    # Format: mysql+pymysql://username:password@host/database_name
    # mysql+pymysql: tells SQLAlchemy to connect to a MySQL database using the PyMySQL driver.
    SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}"

    # Setting SQLALCHEMY_TRACK_MODIFICATIONS to False disables a Flask-SQLAlchemy feature 
    # that signals the application every time a change is made in the database.
    # Disabling it saves memory and improves server performance.
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- File Upload Configuration ---
    # We define the directory on the server where uploaded product images will be stored.
    UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'static/images/products')
    # We set a limit on file size (e.g. 5 Megabytes) to prevent users from uploading massive files.
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

