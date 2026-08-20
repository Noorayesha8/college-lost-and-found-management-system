from ai_match import calculate_match_score
from flask import Flask, render_template, request, redirect, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")

# -----------------------------
# Database Configuration
# -----------------------------
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Upload Folder
UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

db = SQLAlchemy(app)


# -----------------------------
# User Model
# -----------------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")


# -----------------------------
# Item Model
# -----------------------------
class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(150), nullable=False)
    date = db.Column(db.String(30), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    claim_status = db.Column(db.String(20), default="None")
    claimed_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    image = db.Column(db.String(200))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    


# -----------------------------
# Home Page
# -----------------------------
@app.route("/")
def home():
    return render_template("index.html")


# -----------------------------
# Student Registration
# -----------------------------
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        # Check if email already exists
        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email already registered!", "danger")
            return redirect("/register")

        # Hash Password
        hashed_password = generate_password_hash(password)

        # Create Student Account
        new_user = User(
            username=username,
            email=email,
            password=hashed_password,
            role="student"
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Registration Successful! Please Login.", "success")
        return redirect("/student/login")

    return render_template("register.html")


# -----------------------------
# Student Login
# -----------------------------
@app.route("/student/login", methods=["GET", "POST"])
def student_login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        # Find Student
        user = User.query.filter_by(
            email=email,
            role="student"
        ).first()

        if user and check_password_hash(user.password, password):

            session["user_id"] = user.id
            session["username"] = user.username
            session["role"] = user.role

            flash("Welcome Back!", "success")
            return redirect("/student/dashboard")

        flash("Invalid Email or Password!", "danger")

    return render_template("student_login.html")


# -----------------------------
# Admin Login
# -----------------------------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        # Find Admin
        admin = User.query.filter_by(
            email=email,
            role="admin"
        ).first()

        if admin and check_password_hash(admin.password, password):

            session["user_id"] = admin.id
            session["username"] = admin.username
            session["role"] = admin.role

            flash("Welcome Admin!", "success")
            return redirect("/admin/dashboard")

        flash("Invalid Admin Credentials!", "danger")

    return render_template("admin_login.html")


# -----------------------------
# Student Dashboard
# -----------------------------
@app.route("/student/dashboard")
def student_dashboard():

    if "user_id" not in session or session.get("role") != "student":
        return redirect("/student/login")

    total_reports = Item.query.filter_by(user_id=session["user_id"]).count()

    pending_reports = Item.query.filter_by(
        user_id=session["user_id"],
        status="Lost"
    ).count()

    matched_reports = Item.query.filter_by(
        user_id=session["user_id"],
        status="Matched"
    ).count()

    return render_template(
        "student_dashboard.html",
        total_reports=total_reports,
        pending_reports=pending_reports,
        matched_reports=matched_reports
    )


# -----------------------------
# Admin Dashboard
# -----------------------------
@app.route("/admin/dashboard")
def admin_dashboard():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect("/admin/login")

    total_users = User.query.filter_by(role="student").count()

    lost_items = Item.query.filter_by(status="Lost").count()

    found_items = Item.query.filter_by(status="Found").count()

    matched_items = Item.query.filter_by(status="Matched").count()

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        lost_items=lost_items,
        found_items=found_items,
        matched_items=matched_items
    )
# -----------------------------
# Report Lost Item
# -----------------------------
@app.route("/report", methods=["GET", "POST"])
def report():

    if "user_id" not in session or session.get("role") != "student":
        return redirect("/student/login")

    if request.method == "POST":

        filename = ""

        if "image" in request.files:

            image = request.files["image"]

            if image.filename != "":

                filename = secure_filename(image.filename)

                image.save(
                    os.path.join(
                        app.config["UPLOAD_FOLDER"],
                        filename
                    )
                )

        item = Item(
            item_name=request.form["item_name"],
            category=request.form["category"],
            description=request.form["description"],
            location=request.form["location"],
            date=request.form["date"],
            status="Lost",
            image=filename,
            user_id=session["user_id"]
        )

        db.session.add(item)
        db.session.commit()

        flash("Lost Item Reported Successfully!", "success")

        return redirect("/student/dashboard")

    return render_template("report_lost.html")
# -----------------------------
# Add Found Item (Admin)
# -----------------------------
@app.route("/admin/found", methods=["GET", "POST"])
def add_found():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect("/admin/login")

    if request.method == "POST":

        filename = ""

        if "image" in request.files:

            image = request.files["image"]

            if image.filename != "":

                filename = secure_filename(image.filename)

                image.save(
                    os.path.join(
                        app.config["UPLOAD_FOLDER"],
                        filename
                    )
                )

        item = Item(

            item_name=request.form["item_name"],

            category=request.form["category"],

            description=request.form["description"],

            location=request.form["location"],

            date=request.form["date"],

            status="Found",

            image=filename,

            user_id=session["user_id"]

        )

        db.session.add(item)
        db.session.commit()

        flash("Found Item Added Successfully!", "success")

        return redirect("/admin/dashboard")

    return render_template("add_found.html") 
# -----------------------------
# -----------------------------
# View Found Items (Admin)
# -----------------------------
@app.route("/admin/found-items")
def admin_found():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect("/admin/login")

    items = Item.query.filter_by(status="Found").order_by(Item.id.desc()).all()

    return render_template(
        "admin_found.html",
        items=items
    )
# -----------------------------
# Match Lost Item with Found Items
# -----------------------------
@app.route("/admin/match/<int:id>")
def match_item(id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect("/admin/login")

    lost_item = Item.query.get_or_404(id)

    found_items = Item.query.filter_by(status="Found").all()

    matches = []

    for item in found_items:

        score, reasons = calculate_match_score(lost_item, item)
        

        if score >= 30:
            
            matches.append((item, score, reasons))

    matches.sort(key=lambda x: x[1], reverse=True)

    return render_template(
        "match.html",
        lost_item=lost_item,
        matches=matches
    )
# -----------------------------
# Mark Items as Matched
# -----------------------------
@app.route("/admin/markmatched/<int:lost_id>/<int:found_id>")
def mark_matched(lost_id, found_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect("/admin/login")

    lost = Item.query.get_or_404(lost_id)
    found = Item.query.get_or_404(found_id)

    lost.status = "Matched"
    found.status = "Matched"

    db.session.commit()

    flash("Items marked as matched!", "success")

    return redirect("/admin/lost")        
# -----------------------------
# View Lost Reports (Admin)
# -----------------------------
@app.route("/admin/lost")
def admin_lost():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect("/admin/login")

    search = request.args.get("search", "")
    category = request.args.get("category", "")

    query = Item.query.filter_by(status="Lost")

    if search:
        query = query.filter(
            Item.item_name.ilike(f"%{search}%")
        )

    if category:
        query = query.filter_by(category=category)

    items = query.order_by(Item.id.desc()).all()

    return render_template(
        "admin_lost.html",
        items=items,
        search=search,
        category=category
    )
# -----------------------------
# My Reports
# -----------------------------
@app.route("/myreports")
def myreports():

    if "user_id" not in session or session.get("role") != "student":
        return redirect("/student/login")

    items = Item.query.filter_by(
        user_id=session["user_id"]
    ).order_by(Item.id.desc()).all()

    return render_template(
        "my_reports.html",
        items=items
    )
# -----------------------------
# Edit Report
# -----------------------------
@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):

    if "user_id" not in session or session.get("role") != "student":
        return redirect("/student/login")

    item = Item.query.filter_by(
        id=id,
        user_id=session["user_id"]
    ).first_or_404()

    if request.method == "POST":

        item.item_name = request.form["item_name"]
        item.category = request.form["category"]
        item.description = request.form["description"]
        item.location = request.form["location"]
        item.date = request.form["date"]

        db.session.commit()

        flash("Report Updated Successfully!", "success")

        return redirect("/myreports")

    return render_template(
        "edit.html",
        item=item
    )
# -----------------------------
# Delete Report
# -----------------------------
@app.route("/delete/<int:id>")
def delete(id):

    if "user_id" not in session or session.get("role") != "student":
        return redirect("/student/login")

    item = Item.query.filter_by(
        id=id,
        user_id=session["user_id"]
    ).first_or_404()

    db.session.delete(item)
    db.session.commit()

    flash("Report Deleted Successfully!", "success")

    return redirect("/myreports")    
# -----------------------------
# Logout
# -----------------------------
@app.route("/logout")
def logout():

    session.clear()

    flash("Logged out successfully!", "success")

    return redirect("/")
# -----------------------------
# Claim Item
# -----------------------------
@app.route("/claim/<int:id>")
def claim_item(id):

    if "user_id" not in session or session.get("role") != "student":
        return redirect("/student/login")

    item = Item.query.get_or_404(id)

    item.claim_status = "Pending"
    item.claimed_by = session["user_id"]

    db.session.commit()

    flash("Claim request submitted successfully!", "success")

    return redirect("/myreports")
@app.route("/admin/claims")
def admin_claims():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect("/admin/login")

    claims = Item.query.filter_by(
        claim_status="Pending"
    ).all()

    return render_template(
        "claims.html",
        claims=claims
    )    
@app.route("/admin/approve/<int:id>")
def approve_claim(id):

    item = Item.query.get_or_404(id)

    item.claim_status = "Approved"

    item.status = "Matched"

    db.session.commit()

    flash("Claim Approved!", "success")

    return redirect("/admin/claims")
@app.route("/admin/reject/<int:id>")
def reject_claim(id):

    item = Item.query.get_or_404(id)

    item.claim_status = "Rejected"

    db.session.commit()

    flash("Claim Rejected!", "warning")

    return redirect("/admin/claims")    
# -----------------------------
# Create Database
# -----------------------------
if __name__ == "__main__":

    with app.app_context():

        db.create_all()

        # Create admin only if it doesn't exist
        if not User.query.filter_by(email="admin@gmail.com").first():

            admin = User(
                username="Admin",
                email="admin@gmail.com",
               password=generate_password_hash(os.getenv("ADMIN_PASSWORD")),
                role="admin"
            )

            db.session.add(admin)
            db.session.commit()

            print("Admin account created!")

    app.run(debug=True)