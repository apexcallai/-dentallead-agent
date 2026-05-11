import csv
import json
import time
import pandas as pd
from dotenv import load_dotenv
from groq import Groq
import os
import sys

# Add parent directory to path for get_secret
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

load_dotenv()

INPUT_FILE = "qualified_leads.csv"
OUTPUT_FILE = "email_queue.csv"

def get_groq_key():
    """Get Groq API key from env or Streamlit secrets"""
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        try:
            import streamlit as st
            if hasattr(st, 'secrets') and 'GROQ_API_KEY' in st.secrets:
                key = st.secrets["GROQ_API_KEY"]
        except:
            pass
    return key

client = Groq(api_key=get_groq_key())
MODEL = "llama-3.1-8b-instant"

SYSTEM_PROMPT = """You are a professional B2B cold email writer for a company that builds AI voice receptionists for dental practices. 

Your product: An AI voice agent that answers calls 24/7, books appointments, handles patient FAQs, and reduces missed calls by up to 40%.

Rules:
- Keep emails 75-120 words
- Use a specific hook based on the dentist's practice details
- Mention ONE pain point relevant to their practice
- Include one statistic or social proof element
- End with a clear, low-friction CTA (reply or book a 10-min call)
- Sound natural and human, not salesy
- Never use spam trigger words (free, guaranteed, no obligation, etc.)
- Do NOT use the recipient's first name only - use Dr. [Lastname] or their practice name
- Return ONLY the email body text, nothing else"""

SUBJECT_PROMPT = """Write 1 short cold email subject line (3-6 words) for a dental practice.
It should be curiousity-driven, not salesy. No exclamation marks.
Practice: {practice_name}
Services: {services}
Return ONLY the subject line text, nothing else."""

EMAIL_PROMPT = """Write a cold email for this dental practice:

Practice: {practice_name}
Location: {location}
Services: {services}

Product: AI voice receptionist that answers calls 24/7, books appointments, handles patient FAQs.

Write the email body only. No subject line. No greeting like "Hi Dr. X". Start directly with the hook. End with a simple "Best" - NO name after it."""


def generate_subject(practice_name, services):
    prompt = SUBJECT_PROMPT.format(
        practice_name=practice_name,
        services=services,
    )
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "You write short, curiosity-driven email subject lines. Return ONLY the subject text."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.8,
            max_tokens=30,
        )
        subject = response.choices[0].message.content.strip().strip('"').strip("'")
        return subject
    except Exception as e:
        print(f"  Error generating subject: {e}")
        return "Your receptionist never calls in sick"


def generate_email_body(practice_name, location, services):
    prompt = EMAIL_PROMPT.format(
        practice_name=practice_name,
        location=location,
        services=services,
    )
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=300,
        )
        body = response.choices[0].message.content.strip()
        return body
    except Exception as e:
        print(f"  Error generating email: {e}")
        return ""


def generate_emails():
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found. Run scrape_emails.py first.")
        return

    df = pd.read_csv(INPUT_FILE)
    if df.empty:
        print("No leads to process.")
        return

    queue = []
    total = len(df)

    print(f"Generating emails for {total} leads...\n")

    for idx, row in df.iterrows():
        practice = row.get("practice_name", "Dental Practice")
        location = row.get("address", "London")
        services = row.get("services", "General Dentistry")
        email = row.get("email", "")
        website = row.get("website", "")
        phone = row.get("phone", "")

        if not email:
            continue

        print(f"[{idx+1}/{total}] {practice} ({email})")

        subject = generate_subject(practice, services)
        body = generate_email_body(practice, location, services)

        if not body:
            print(f"  Skipped: Failed to generate email\n")
            continue

        queue.append({
            "practice_name": practice,
            "email": email,
            "website": website,
            "phone": phone,
            "address": location,
            "services": services,
            "subject": subject,
            "body": body,
        })

        print(f"  Subject: {subject}\n")

        time.sleep(0.5)

    if queue:
        out_df = pd.DataFrame(queue)
        out_df.to_csv(OUTPUT_FILE, index=False)
        print(f"\nDone! {len(queue)} emails saved to {OUTPUT_FILE}")
    else:
        print("\nNo emails generated.")


if __name__ == "__main__":
    generate_emails()
