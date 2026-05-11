import csv
import smtplib
import ssl
import time
import os
import pandas as pd
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

INPUT_FILE = "email_queue.csv"
SENT_LOG = "sent_log.csv"

def get_secret(key, default=""):
    val = os.getenv(key, default)
    if not val:
        try:
            import streamlit as st
            if hasattr(st, 'secrets') and key in st.secrets:
                val = st.secrets[key]
        except:
            pass
    return val

GMAIL_USER = get_secret("GMAIL_USER")
GMAIL_APP_PASSWORD = get_secret("GMAIL_APP_PASSWORD")
FROM_NAME = get_secret("FROM_NAME", "")
FROM_COMPANY = get_secret("FROM_COMPANY", "APEXCALL AI")

DAILY_LIMIT = 50
DELAY_SECONDS = 3


def create_smtp_connection():
    context = ssl.create_default_context()
    server = smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context)
    server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
    return server


def load_sent_emails():
    if not os.path.exists(SENT_LOG):
        return set()
    try:
        df = pd.read_csv(SENT_LOG)
        if "email" in df.columns:
            emails = df["email"].dropna().str.lower().str.strip().tolist()
            return set(emails)
    except Exception:
        pass
    return set()


def log_sent(email, practice_name, subject, status):
    file_exists = os.path.exists(SENT_LOG)
    with open(SENT_LOG, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["email", "practice_name", "subject", "status", "sent_at"])
        from datetime import datetime
        writer.writerow([email, practice_name, subject, status, datetime.now().isoformat()])


def send_email(server, to_email, subject, body):
    msg = MIMEMultipart("alternative")
    
    sender_name = FROM_NAME.strip() if FROM_NAME and FROM_NAME.strip() else FROM_COMPANY
    msg["From"] = f"{sender_name} <{GMAIL_USER}>"
    msg["To"] = to_email
    msg["Subject"] = subject

    body_clean = body.strip()
    body_clean = body_clean.rstrip()
    suffixes_to_remove = ["Best", "Best,", "Emily", "Emily Wilson", "Emily Patel", "Eleanor Thompson", "Rachel", "Oliver", "Emily J. Miller", "Emily Waters", "Emily W"]
    for suffix in suffixes_to_remove:
        if body_clean.endswith(suffix):
            body_clean = body_clean[:-len(suffix)].strip()
            break
    
    if not body_clean.endswith("Best") and not body_clean.endswith("Best,"):
        body_clean += "\n\nBest"
    
    signoff = FROM_NAME.strip() if FROM_NAME and FROM_NAME.strip() else FROM_COMPANY
    body_clean += f"\n{signoff}"
    body_clean += "\n\nLearn more: https://apexcallai.github.io/"

    html_body = body_clean.replace("\n", "<br>\n")
    html_full = f"""
<html>
<body style="font-family: Arial, sans-serif; font-size: 14px; line-height: 1.6; color: #333;">
<div style="max-width: 600px; margin: 0 auto; padding: 20px;">
{html_body}
</div>
</body>
</html>"""

    text_part = MIMEText(body_clean, "plain")
    html_part = MIMEText(html_full, "html")
    msg.attach(text_part)
    msg.attach(html_part)

    try:
        server.sendmail(GMAIL_USER, to_email, msg.as_string())
        return True
    except Exception as e:
        print(f"  Failed to send: {e}")
        return False


def send_emails(dry_run=False):
    if not GMAIL_USER or GMAIL_USER == "your_email@gmail.com":
        print("Error: Set GMAIL_USER and GMAIL_APP_PASSWORD in .env file first.")
        return

    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found. Run generate_emails.py first.")
        return

    df = pd.read_csv(INPUT_FILE)
    if df.empty:
        print("No emails in queue.")
        return

    sent_already = load_sent_emails()

    to_send = []
    for _, row in df.iterrows():
        email = row.get("email", "")
        if email:
            email_norm = str(email).lower().strip()
            if email_norm not in sent_already:
                to_send.append(row)

    if not to_send:
        print("All emails already sent. Nothing to do.")
        return

    to_send = to_send[:DAILY_LIMIT]

    if dry_run:
        print(f"\n=== DRY RUN ({len(to_send)} emails) ===\n")
        for i, row in enumerate(to_send):
            print(f"  {i+1}. {row['practice_name']} <{row['email']}>")
            print(f"     Subject: {row['subject']}")
            print(f"     Body: {row['body'][:80]}...")
            print()
        print("Run with --send flag to actually send emails.")
        return

    print(f"\nSending {len(to_send)} emails via Gmail...")
    print(f"Daily limit: {DAILY_LIMIT} | Delay: {DELAY_SECONDS}s between emails\n")

    try:
        server = create_smtp_connection()
        print("Connected to Gmail SMTP.\n")
    except Exception as e:
        print(f"Failed to connect to Gmail: {e}")
        return

    sent_count = 0
    failed_count = 0

    for i, row in enumerate(to_send):
        email = row["email"]
        practice = row.get("practice_name", "Unknown")
        subject = row.get("subject", "Your AI receptionist")
        body = row.get("body", "")

        print(f"[{i+1}/{len(to_send)}] {practice} <{email}>")

        success = send_email(server, email, subject, body)

        if success:
            log_sent(email, practice, subject, "sent")
            sent_count += 1
            print(f"  Sent OK\n")
        else:
            log_sent(email, practice, subject, "failed")
            failed_count += 1

        if i < len(to_send) - 1:
            time.sleep(DELAY_SECONDS)

    try:
        server.quit()
    except Exception:
        pass

    print(f"\nDone! Sent: {sent_count} | Failed: {failed_count}")
    print(f"Log saved to {SENT_LOG}")


if __name__ == "__main__":
    import sys
    dry_run = "--send" not in sys.argv
    send_emails(dry_run=dry_run)
