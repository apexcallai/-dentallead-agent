import csv
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
import pandas as pd
from pathlib import Path

INPUT_FILE = "leads.csv"
OUTPUT_FILE = "qualified_leads.csv"

EMAIL_REGEX = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
)

SKIP_PATTERNS = [
    re.compile(r"\.(png|jpg|jpeg|gif|svg|css|js|pdf|ico)", re.IGNORECASE),
    re.compile(r"example\.com|test\.com|localhost|sentry|wixpress|google|facebook|twitter|instagram|linkedin|youtube|tiktok", re.IGNORECASE),
]

CONTACT_PATHS = ["/contact", "/contact-us", "/about", "/about-us", "/team"]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

session = requests.Session()
session.headers.update(HEADERS)
session.timeout = 15


def is_valid_email(email):
    if not email or "@" not in email:
        return False
    email = email.strip().lower()
    for pattern in SKIP_PATTERNS:
        if pattern.search(email):
            return False
    if email.endswith((".png", ".jpg", ".gif", ".svg", ".css", ".js")):
        return False
    if len(email) < 6 or len(email) > 254:
        return False
    return True


def extract_emails_from_html(html_text):
    found = EMAIL_REGEX.findall(html_text)
    return list(set(e.strip().lower() for e in found if is_valid_email(e)))


def fetch_page(url):
    try:
        resp = session.get(url, timeout=15, allow_redirects=True)
        if resp.status_code == 200 and "text/html" in resp.headers.get("content-type", ""):
            return resp.text
    except Exception:
        pass
    return None


def scrape_website_emails(base_url):
    parsed = urlparse(base_url)
    domain = parsed.netloc.lower().replace("www.", "")
    all_emails = set()

    homepage_html = fetch_page(base_url)
    if homepage_html:
        all_emails.update(extract_emails_from_html(homepage_html))

    for path in CONTACT_PATHS:
        contact_url = urljoin(base_url, path)
        html = fetch_page(contact_url)
        if html:
            all_emails.update(extract_emails_from_html(html))
        time.sleep(0.5)

    priority_emails = [e for e in all_emails if domain in e.split("@")[1]]
    other_emails = [e for e in all_emails if domain not in e.split("@")[1]]

    if priority_emails:
        return priority_emails[0]
    if other_emails:
        return other_emails[0]
    return ""


def scrape_website_services(base_url):
    html = fetch_page(base_url)
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(separator=" ", strip=True)
    keywords = [
        "implant", "cosmetic", "whitening", "orthodontic", "braces",
        "veneer", "crown", "bridge", "root canal", "hygienist",
        "invisalign", "emergency", "nhs", "private", "sedation",
        "denture", "filling", "extraction", "check-up", "cleaning",
    ]
    found = [k for k in keywords if k.lower() in text.lower()]
    return ", ".join(found[:6]) if found else "General Dentistry"


def process_leads():
    if not Path(INPUT_FILE).exists():
        print(f"Error: {INPUT_FILE} not found. Create it first with dentist data.")
        return

    df = pd.read_csv(INPUT_FILE)
    results = []
    total = len(df)

    print(f"Processing {total} leads...\n")

    for idx, row in df.iterrows():
        practice = row.get("practice_name", "Unknown")
        website = row.get("website", "")
        phone = row.get("phone", "")
        address = row.get("address", "")
        services = row.get("services", "")

        print(f"[{idx+1}/{total}] {practice} - {website}")

        if not website or not isinstance(website, str) or not website.startswith("http"):
            print(f"  Skipped: No valid website\n")
            continue

        email = scrape_website_emails(website)
        if not email:
            print(f"  No email found\n")
            continue

        if not services or services == "General Dentistry":
            services = scrape_website_services(website)

        results.append({
            "practice_name": practice,
            "website": website,
            "phone": phone,
            "address": address,
            "services": services,
            "email": email,
        })
        print(f"  Found: {email}\n")

        time.sleep(1)

    if results:
        out_df = pd.DataFrame(results)
        out_df.to_csv(OUTPUT_FILE, index=False)
        print(f"\nDone! {len(results)} leads with emails saved to {OUTPUT_FILE}")
    else:
        print("\nNo emails found. Check your leads.csv and try again.")


if __name__ == "__main__":
    process_leads()
