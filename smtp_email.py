import smtplib
from email.message import EmailMessage

def send_department_email(
    recipient,
    complaint_id,
    title,
    category,
    description,
    priority
):

    sender_email = "cms.project.team1@gmail.com"
    app_password = "vzjduthdrabksqae"

    msg = EmailMessage()

    msg["Subject"] = f"New Complaint #{complaint_id}"
    msg["From"] = sender_email
    msg["To"] = recipient

    msg.set_content(f"""
Complaint ID: {complaint_id}

Title: {title}

Category: {category}

Description: {description}

Priority: {priority}
""")

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(sender_email, app_password)
        server.send_message(msg)

    print("EMAIL SENT SUCCESSFULLY")