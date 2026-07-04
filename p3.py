import csv
import logging
import os
import smtplib
import time
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# ==========================================
# 1. LOGGING CONFIGURATION (Fixed for Windows Encoding)
# ==========================================
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# File Handler: Forces UTF-8 encoding so emojis save properly to the file
file_handler = logging.FileHandler("email_bot.log", encoding="utf-8")
file_handler.setFormatter(
    logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
)
logger.addHandler(file_handler)

# Console Handler: Standard output for your terminal
console_handler = logging.StreamHandler()
console_handler.setFormatter(
    logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
)
logger.addHandler(console_handler)

# ==========================================
# 2. CONFIGURATION & CREDENTIALS
# ==========================================
SENDER_EMAIL = "your_email"
# ⚠️ MAKE SURE THIS IS YOUR 16-CHARACTER APP PASSWORD (NO SPACES)
APP_PASSWORD = "your_app_password"  # Replace with your actual app password

CSV_FILE = "recipients.csv"
ATTACHMENT_PATH = "me.jpg"  # Change to None if you don't have an attachment yet

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
MAX_RETRIES = 3
RETRY_DELAY = 5

# ==========================================
# 3. CORE FUNCTIONS
# ==========================================
def send_email_with_retry(
    receiver_email, subject, body, attachment_path=None
):
    message = MIMEMultipart()
    message["From"] = SENDER_EMAIL
    message["To"] = receiver_email
    message["Subject"] = subject
    message.attach(MIMEText(body, "plain"))

    if attachment_path and os.path.exists(attachment_path):
        try:
            filename = os.path.basename(attachment_path)
            with open(attachment_path, "rb") as attachment:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(attachment.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition", f"attachment; filename= {filename}"
            )
            message.attach(part)
        except Exception as e:
            logging.error(f"Failed to process attachment {attachment_path}: {e}")
            return False

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            # Removed emojis from console logs to prevent Windows crashes
            logging.info(f"Attempt {attempt}/{MAX_RETRIES}: Sending to {receiver_email}...")

            with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
                server.starttls()
                server.login(SENDER_EMAIL, APP_PASSWORD)
                server.sendmail(SENDER_EMAIL, receiver_email, message.as_string())

            logging.info(f"Success! Email sent to {receiver_email}")
            return True

        except (smtplib.SMTPException, IOError) as err:
            logging.warning(f"Attempt {attempt} failed for {receiver_email}. Error: {err}")
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY)
            else:
                logging.error(f"Failed to send email to {receiver_email} after {MAX_RETRIES} attempts.")

    return False

# ==========================================
# 4. SCRIPT EXECUTION
# ==========================================
if __name__ == "__main__":
    if not os.path.exists(CSV_FILE):
        logging.critical(f"CSV file '{CSV_FILE}' not found! Please create it.")
        exit(1)

    logging.info("Starting Automated Email Bot Session...")
    success_count = 0
    failure_count = 0

    with open(CSV_FILE, mode="r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            recipient_email = row.get("email")
            recipient_name = row.get("name", "Valued Customer")

            if not recipient_email:
                continue

            personalized_subject = f"Hello {recipient_name}, Your Weekly Report"
            personalized_body = f"Hi {recipient_name},\n\nPlease find attached your report.\n\nBest regards,\nAutomated Bot"

            success = send_email_with_retry(
                receiver_email=recipient_email,
                subject=personalized_subject,
                body=personalized_body,
                attachment_path=ATTACHMENT_PATH if os.path.exists(ATTACHMENT_PATH or '') else None,
            )

            if success:
                success_count += 1
            else:
                failure_count += 1

    logging.info(f"Session Finished. Success: {success_count} | Failed: {failure_count}")