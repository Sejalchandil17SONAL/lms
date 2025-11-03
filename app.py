import os
from flask import Flask, render_template, request, redirect, url_for, session
from customer.models import db, Customer
from send_email import send_mail
from sqlalchemy import or_


app = Flask(__name__)

# Determine database URL: prefer env var DATABASE_URL, otherwise use a sqlite file in instance/
basedir = os.path.abspath(os.path.dirname(__file__))
database_url = os.environ.get('DATABASE_URL')
if not database_url:
    instance_dir = os.path.join(basedir, 'instance')
    os.makedirs(instance_dir, exist_ok=True)
    db_path = os.path.join(instance_dir, 'users.db')
    database_url = f"sqlite:///{db_path}"

app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = os.environ.get('SECRET_KEY', "your_secret_key")  # important for session

# Initialize SQLAlchemy
db.init_app(app)

# Create tables if they don't exist
with app.app_context():
    db.create_all()


# ------------------- Routes -------------------

@app.route("/")
def home():
    return render_template("home.html")


@app.route("/sign_up", methods=["GET", "POST"])
def customer_reg():
    if request.method == "POST":
        name = request.form.get("full-name")
        email = request.form.get("email")
        password = request.form.get("password")
        gender = request.form.get("gender")
        mobile = request.form.get("mobile") or ""

        # Save to database (ensure phone is stored as string)
        new_customer = Customer(
            name=name, email=email, password=password, gender=gender, phone=str(mobile)
        )
        db.session.add(new_customer)
        db.session.commit()

        # Send welcome email (best-effort: do not block or fail registration)
        try:
            subject = "Welcome to My Library"
            body = f"Hi {name},\n\nThank you for registering at our library.\n\nRegards,\nLibrary Team"
            # send_mail returns (success: bool, msg: str)
            _success, _msg = send_mail(email, subject, body)
        except Exception:
            # Swallow exceptions to avoid breaking the registration flow
            pass

        return redirect(url_for("home"))
    return render_template("customer_reg.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        # Admin login
        if email == "admin@gmail.com" and password == "123":
            session['user'] = email
            return redirect(url_for('dashboard'))

        # Customer login
        user = Customer.query.filter_by(email=email, password=password).first()
        if user:
            session['user'] = user.email
            return redirect(url_for("home"))
        else:
            error = "Invalid email or password."

    return render_template("login.html", error=error)


@app.route("/all_customers")
def all_customers():
    customers = Customer.query.all()
    return render_template("all_customer.html", customers=customers)


# New search route to support searching by id, name, email, or phone (from GET form)
@app.route("/search")
def search():
    query = request.args.get('query', '').strip()
    if not query:
        return redirect(url_for('all_customers'))

    # build filters for name/email/phone (case-insensitive) and id when numeric
    filters = [
        Customer.name.ilike(f"%{query}%"),
        Customer.email.ilike(f"%{query}%"),
        Customer.phone.ilike(f"%{query}%")
    ]
    if query.isdigit():
        filters.append(Customer.id == int(query))

    customers = Customer.query.filter(or_(*filters)).all()
    return render_template('all_customer.html', customers=customers)


@app.route("/dashboard")
def dashboard():
    if 'user' in session:
        return f"Welcome {session['user']}! This is your dashboard."
    return redirect(url_for('login'))


# Delete Customer
@app.route("/delete_customer/<int:id>", methods=["GET", "POST"])
def delete_customer(id):
    customer = Customer.query.get_or_404(id)
    db.session.delete(customer)
    db.session.commit()
    return redirect(url_for("all_customers"))


# Update Customer
@app.route("/update_customer/<int:id>", methods=["GET", "POST"])
def update_customer(id):
    customer = Customer.query.get_or_404(id)
    if request.method == "POST":
        customer.name = request.form.get("full-name")
        customer.email = request.form.get("email")
        customer.password = request.form.get("password")
        customer.gender = request.form.get("gender")
        customer.phone = request.form.get("mobile")
        db.session.commit()
        return redirect(url_for("all_customers"))
    return render_template("update_customer.html", customer=customer)





# ------------------- Run App -------------------
if __name__ == "__main__":
    app.run(debug=True)