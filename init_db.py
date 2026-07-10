import pymysql
from config import Config

# 1. Connect to the MySQL Server
# Before we can create tables, we must ensure the 'ecommerce_db' database exists.
# We connect directly to the MySQL server (host, user, password) without specifying a database.
try:
    print(f"Connecting to MySQL server at '{Config.DB_HOST}'...")
    connection = pymysql.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD
    )
    
    # A cursor allows us to execute raw SQL statements against the server.
    cursor = connection.cursor()
    
    # Execute SQL command to create database if it doesn't exist yet.
    # This keeps it easy so you don't have to write MySQL setup commands manually.
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.DB_NAME}")
    print(f"Database '{Config.DB_NAME}' verified/created successfully.")
    
    # Close the direct server connection.
    connection.close()
    
except Exception as e:
    print("\n--- DATABASE CONNECTION ERROR ---")
    print(f"Could not connect to MySQL: {e}")
    print("Steps to resolve:")
    print("1. Make sure your MySQL Server is installed and running.")
    print("2. Open config.py and verify DB_HOST, DB_USER, and DB_PASSWORD match your local MySQL settings.")
    print("---------------------------------\n")
    exit(1)

# 2. Initialize Database Tables
# Now that the database exists, we can import our Flask application's database object 
# and use SQLAlchemy's helper function to create all our tables.
from app import app, db

# In Flask, we must run database commands inside an 'app context' so Flask knows 
# which application configuration settings to use.
with app.app_context():
    print("Initializing database tables...")
    # db.create_all() looks at all models we defined (like the User model in app.py)
    # and automatically creates them as SQL tables in MySQL if they do not exist.
    db.create_all()
    print("All database tables created successfully!")
