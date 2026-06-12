from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user
)
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from config import Config
from models import db, User, Complaint
import requests
import json
import os
import smtplib
from email.mime.text import MIMEText
from werkzeug.utils import secure_filename
from yolo.detect import detect_object
from ml.predict import predict_priority_ml
from email_mapping import DEPARTMENT_EMAILS
from smtp_email import send_department_email

GEMINI_API_KEY = "API_KEY_REMOVED"



def generate_ai_recommendation(description):

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"

    prompt = f"""
    Analyze this civic complaint:

    {description}

    Return:

    Priority:
    Recommendation:
    """

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ]
    }

    response = requests.post(
        url,
        headers={"Content-Type": "application/json"},
        json=payload
    )

    result = response.json()

    print(result)

    try:
        return result["candidates"][0]["content"]["parts"][0]["text"]

    except Exception as e:
        return f"ERROR: {str(e)} | RESPONSE: {result}"


def predict_priority(text):

    text = text.lower()

    high_keywords = [
        "accident",
        "danger",
        "collapsed",
        "emergency",
        "fire",
        "injury",
        "death",
        "flood",
        "flooding",
        "burst pipe",
        "road risk",
        "sinkhole",
        "unsafe",
        "electric shock",
        "live wire",
        "crime",
        "robbery"
    ]

    medium_keywords = [
        "water leakage",
        "power cut",
        "garbage overflow",
        "broken road",
        "street light",
        "pothole",
        "drainage",
        "traffic signal"
    ]

    for word in high_keywords:
        if word in text:
            return "High"

    for word in medium_keywords:
        if word in text:
            return "Medium"

    return "Low"


# --------------------------------------------------
# APP CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)

app.config.from_object(Config)

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)

login_manager.login_view = "login"


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

with app.app_context():
    db.create_all()


# --------------------------------------------------
# USER LOADER
# --------------------------------------------------

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.route("/")
def home():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# --------------------------------------------------
# REGISTER
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        existing_email = User.query.filter_by(
            email=email
        ).first()

        if existing_email:
            return "Email already exists"

        existing_username = User.query.filter_by(
            username=username
        ).first()

        if existing_username:
            return "Username already exists"

        hashed_password = generate_password_hash(
            password
        )

        role = "user"

        if email.lower() == "admin@gmail.com":
            role = "admin"

        new_user = User(
            username=username,
            email=email,
            password=hashed_password,
            role=role
        )

        db.session.add(new_user)
        db.session.commit()

        return redirect(
            url_for("login")
        )

    return render_template("register.html")



# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(
            email=email
        ).first()

        if user and check_password_hash(
            user.password,
            password
        ):

            login_user(user)

            return redirect(
                url_for("dashboard")
            )

        flash("Invalid Credentials")

    return render_template(
        "login.html"
    )

# -------------------------------------------------- 
# DASHBOARD 
# --------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    if current_user.role != "admin":
        return redirect(url_for("my_complaints"))

    total = Complaint.query.count()

    total = Complaint.query.count()

    pending = Complaint.query.filter_by(
        status="Pending"
    ).count()

    resolved = Complaint.query.filter_by(
        status="Resolved"
    ).count()

    critical = Complaint.query.filter_by(
        priority="High"
    ).count()

    roads = Complaint.query.filter_by(
        category="Roads"
    ).count()

    garbage = Complaint.query.filter_by(
        category="Garbage"
    ).count()

    water = Complaint.query.filter_by(
        category="Water Supply"
    ).count()

    electricity = Complaint.query.filter_by(
        category="Electricity"
    ).count()

    # AI INSIGHTS

    category_counts = {
        "Roads": roads,
        "Garbage": garbage,
        "Water Supply": water,
        "Electricity": electricity
    }

    most_reported = max(
        category_counts,
        key=category_counts.get
    )

    high_priority_count = Complaint.query.filter_by(
        priority="High"
    ).count()

    resolution_rate = 0

    if total > 0:
        resolution_rate = round(
            (resolved / total) * 100,
            1
        )

    insights = []

    insights.append(
        f"Most reported category is {most_reported}."
    )

    insights.append(
        f"{pending} complaints are currently pending."
    )

    if high_priority_count > 0:
        insights.append(
            f"{high_priority_count} high-priority complaints require urgent attention."
        )

    insights.append(
        f"Resolution rate is {resolution_rate}%."
    )

    if most_reported == "Roads":
        insights.append(
            "Road infrastructure should be prioritized."
        )

    elif most_reported == "Garbage":
        insights.append(
            "Waste management services require attention."
        )

    elif most_reported == "Water Supply":
        insights.append(
            "Water supply infrastructure should be reviewed."
        )

    return render_template(
        "dashboard.html",
        total=total,
        pending=pending,
        resolved=resolved,
        critical=critical,
        roads=roads,
        garbage=garbage,
        water=water,
        electricity=electricity,
        most_reported=most_reported,
        high_priority_count=high_priority_count,
        resolution_rate=resolution_rate,
        insights=insights
    )
     # --------------------------------------------------
# SUBMIT COMPLAINT
# --------------------------------------------------
@app.route("/submit-complaint", methods=["GET", "POST"])
@login_required
def submit_complaint():
    print("SUBMIT COMPLAINT ROUTE HIT")

    if request.method == "POST":

        title = request.form["title"]
        category = request.form["category"]
        description = request.form["description"]

        priority = predict_priority_ml(description)

        department_mapping = {
            "Roads": "Roads Department",
            "Garbage": "Sanitation Department",
            "Water Supply": "Water Supply Department",
            "Electricity": "Electrical Department"
        }

        department = department_mapping.get(
            category,
            "General Administration"
        )

        ai_recommendation = generate_ai_recommendation(
            description
        )

        latitude = request.form.get("latitude")
        longitude = request.form.get("longitude")

        image = request.files.get("image")

        detected_object = "None"
        confidence = 0

        if image and image.filename:

            filename = secure_filename(image.filename)

            filepath = os.path.join(
                "uploads",
                filename
            )

            image.save(filepath)
            print("IMAGE RECEIVED")
            detected_object, confidence = detect_object(filepath)

            print("YOLO DETECTED:", detected_object)
            print("CONFIDENCE:", confidence)

        existing_complaint = None

        if latitude and longitude:

            existing_complaint = Complaint.query.filter(
                Complaint.category == category
            ).filter(
                Complaint.latitude.between(
                    float(latitude) - 0.001,
                    float(latitude) + 0.001
                )
            ).filter(
                Complaint.longitude.between(
                    float(longitude) - 0.001,
                    float(longitude) + 0.001
                )
            ).first()

        if (
            existing_complaint and
            existing_complaint.title.lower() == title.lower()
        ):

            flash("Similar complaint already exists!")

            return redirect(
                url_for("submit_complaint")
            )

        print("LAT:", latitude)
        print("LON:", longitude)

        complaint = Complaint(
            title=title,
            category=category,
            description=description,
            priority=priority,
            department=department,
            tracking_status="Submitted",
            ai_recommendation=ai_recommendation,
            latitude=float(latitude) if latitude else None,
            longitude=float(longitude) if longitude else None,
            user_id=current_user.id
        )
        db.session.add(complaint)
        db.session.commit()

        department_email = DEPARTMENT_EMAILS.get(category)  
        print("================================")
        print("SMTP SECTION REACHED")
        print("CATEGORY =", category)
        print("EMAIL =", department_email)
        print("================================")

        print("=" * 50)
        print("CATEGORY:", category)
        print("EMAIL:", department_email)
        print("=" * 50)

        if department_email:
            try:

                print("FUNCTION:", send_department_email)
                print("MODULE:", send_department_email.__module__)
                send_department_email(
    
                        department_email,
                        complaint.id,
                        complaint.title,
                        complaint.category,
                        complaint.description,
                        complaint.priority
                
)
                flash(
        "Complaint submitted and email sent successfully to the concerned authority!",
        "success"
    )
            except Exception as e:
                print(
                    "EMAIL ERROR:",
                    str(e)
                )
                import traceback
                traceback.print_exc()

        return redirect(
            url_for("complaints")
        )

    return render_template(
        "submit_complaint.html"
    )
# --------------------------------------------------
# VIEW COMPLAINTS
# --------------------------------------------------


@app.route("/complaints")
@login_required
def complaints():

    if current_user.role != "admin":
        return redirect(url_for("my_complaints"))

    

    complaints = Complaint.query.order_by(
        Complaint.created_at.desc()
    ).all()

    return render_template(
        "complaints.html",
        complaints=complaints
    )

   
# --------------------------------------------------
# HEATMAP
# --------------------------------------------------

@app.route("/heatmap")
@login_required
def heatmap():

    if current_user.role != "admin":
        return redirect(url_for("my_complaints"))

    

    complaints = Complaint.query.all()

    return render_template(
        "heatmap.html",
        complaints=complaints
    )



    # --------------------------------------------------
# RESOLVE COMPLAINT
# --------------------------------------------------

@app.route("/resolve/<int:complaint_id>")
@login_required
def resolve_complaint(complaint_id):

    complaint = Complaint.query.get_or_404(
        complaint_id
    )

    complaint.status = "Resolved"

    db.session.commit()

    return redirect(
        url_for("complaints")
    )


@app.route("/ai-analysis/<int:complaint_id>")
@login_required
def ai_analysis(complaint_id):

    complaint = Complaint.query.get_or_404(
        complaint_id
    )

    return f"""
    <h2>AI Analysis</h2>
    <pre>{complaint.ai_recommendation}</pre>
    """
@app.route("/my-complaints")
@login_required
def my_complaints():

    complaints = Complaint.query.filter_by(
        user_id=current_user.id
    ).all()

    return render_template(
        "my_complaints.html",
        complaints=complaints
    )
@app.route("/update-tracking/<int:complaint_id>/<status>")
@login_required
def update_tracking(complaint_id, status):

    complaint = Complaint.query.get_or_404(
        complaint_id
    )

    complaint.tracking_status = status

    db.session.commit()

    return redirect(
        url_for("complaints")
    )
# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
@login_required
def logout():

    logout_user()

    return redirect(
        url_for("login")
    )


# --------------------------------------------------
# RUN APP
# --------------------------------------------------
@app.route("/ai-test")
def ai_test():

    result = generate_ai_recommendation(
        "Severe flooding near school and traffic is blocked."
    )

    return f"<pre>{result}</pre>"






if __name__ == "__main__":
    app.run(debug=True)

