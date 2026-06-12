class Config:
    SECRET_KEY = "smart_complaint_secret_key"

    SQLALCHEMY_DATABASE_URI = "sqlite:///complaints.db"

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = "uploads"