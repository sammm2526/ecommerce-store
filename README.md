# E-Commerce Web Application - Milestone 1

Welcome! This is Milestone 1 of building your full-stack E-Commerce Web Application. The focus of this milestone is initializing the project structure, setting up a Python Flask application, configuring a MySQL database connection placeholder, and defining basic placeholder routes.

---

## Project Directory Structure

Your project now has the following structure:

```text
ecommerce-store/
│
├── app.py              # Main entry point of the Flask application (runs the server)
├── config.py           # Configuration file containing database credentials and app settings
├── requirements.txt    # Lists Python library dependencies required by this project
│
├── static/             # Stores static frontend files (CSS, JS, Images)
│   ├── css/            # Folder for custom stylesheets
│   ├── js/             # Folder for custom JavaScript scripts
│   └── images/         # Folder for static images (e.g., product images, logos)
│
├── templates/          # Folder that will contain your HTML templates (views)
└── README.md           # This explanation file
```

---

## File Explanations

### 1. `requirements.txt`
This file contains the list of all external Python libraries needed for the project:
*   **`Flask`**: The lightweight Python framework we use to build our web application.
*   **`Flask-SQLAlchemy`**: A wrapper around SQLAlchemy that makes it easy to interact with databases in a Flask app.
*   **`PyMySQL`**: A database driver that allows Python to communicate with a MySQL database.
*   **`python-dotenv`**: Allows loading database credentials or keys from a hidden `.env` file (useful for security).

### 2. `config.py`
This file acts as a centralized place to store configuration parameters:
*   `SECRET_KEY`: Used by Flask to secure sessions (like user logins) and prevent hackers from modifying cookies.
*   `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`: Database connection parameters pointing to localhost and default MySQL root credentials.
*   `SQLALCHEMY_DATABASE_URI`: Combines our database credentials into a single connection string.
*   `SQLALCHEMY_TRACK_MODIFICATIONS`: Set to `False` to save server memory and improve speed.

### 3. `app.py`
This is the core of our server:
*   Loads configurations from `config.py`.
*   Initializes Flask and Flask-SQLAlchemy.
*   Defines the **routes** (URLs) that handle requests and return responses.
*   Runs the local development server when executed directly.

---

## Flask Concepts Explained (For Beginners)

### What is Flask?
**Flask** is a micro web framework written in Python. It is called "micro" because it does not require particular tools or libraries. It provides the essentials for creating a web application (like handling routing, templates, and sessions) without forcing a strict project layout on you. It is highly customizable and easy for beginners to learn.

### What does `app = Flask(__name__)` do?
*   `app` is an instance of the `Flask` class. This instance represents your web application.
*   `__name__` is a special Python built-in variable that represents the name of the current module. Flask uses it to determine where the application is located on your computer, which is necessary so Flask knows where to look for folders like `templates/` and `static/`.

### What does `@app.route()` mean?
*   In Python, `@` denotes a **decorator**. A decorator wraps a function to modify or register its behavior.
*   `@app.route('/path')` registers the function below it as a **route handler** for that specific URL path.
*   For example, when a user goes to `http://127.0.0.1:5000/login`, Flask sees the `@app.route('/login')` decorator and runs the `login()` function, sending its return value ("Login Page") back to the user's browser.

---

## How to Set Up and Run the Project

### Step 1: Install Dependencies
Open your terminal or command prompt inside the `ecommerce-store` folder and run the following command to install the required Python packages:

```bash
pip install -r requirements.txt
```

### Step 2: Configure MySQL
In `config.py`, we defined default connection parameters:
*   `DB_HOST = "localhost"`
*   `DB_USER = "root"`
*   `DB_PASSWORD = ""`
*   `DB_NAME = "ecommerce_db"`

*Note: You do not need to create the database or database tables yet. We will configure and set up the MySQL database in the next milestone.*

### Step 3: Run the Application
Start the Flask development server by running `app.py` using Python:

```bash
python app.py
```

You should see output indicating the server is running, usually at:
`* Running on http://127.0.0.1:5000`

---

## How to Verify Every Route

While the server is running, open your web browser and visit the following URLs. Verify that the correct placeholder text is displayed on the page:

1.  **Home Page**: [http://127.0.0.1:5000/](http://127.0.0.1:5000/) (Displays: "Home Page")
2.  **Login**: [http://127.0.0.1:5000/login](http://127.0.0.1:5000/login) (Displays: "Login Page")
3.  **Register**: [http://127.0.0.1:5000/register](http://127.0.0.1:5000/register) (Displays: "Register Page")
4.  **Products**: [http://127.0.0.1:5000/products](http://127.0.0.1:5000/products) (Displays: "Products Page")
5.  **Cart**: [http://127.0.0.1:5000/cart](http://127.0.0.1:5000/cart) (Displays: "Cart Page")
6.  **Checkout**: [http://127.0.0.1:5000/checkout](http://127.0.0.1:5000/checkout) (Displays: "Checkout Page")
7.  **Dashboard**: [http://127.0.0.1:5000/dashboard](http://127.0.0.1:5000/dashboard) (Displays: "Dashboard Page")
8.  **Admin**: [http://127.0.0.1:5000/admin](http://127.0.0.1:5000/admin) (Displays: "Admin Page")
