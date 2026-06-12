from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(db.String(100), unique=True, nullable=False)

    email = db.Column(db.String(120), unique=True, nullable=False)

    password = db.Column(db.String(255), nullable=False)

    role = db.Column(db.String(20), default="user")

    complaints = db.relationship(
        "Complaint",
        backref="user",
        lazy=True
    )


class Complaint(db.Model):
    
    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(255), nullable=False)

    description = db.Column(db.Text, nullable=False)

    category = db.Column(db.String(100))

    priority = db.Column(db.String(50))

    department = db.Column(db.String(100))  

    email_sent = db.Column(db.Boolean, default=False)

    status = db.Column(db.String(50), default="Pending")


    tracking_status = db.Column(
    db.String(50),
    default="Submitted"
)
    
    ai_recommendation = db.Column(db.Text)

    latitude = db.Column(db.Float)

    longitude = db.Column(db.Float)


    image_path = db.Column(db.String(255))

    created_at = db.Column(
        db.DateTime,
        default=datetime.now
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id")
    )
  