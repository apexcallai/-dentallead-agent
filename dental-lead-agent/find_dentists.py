import requests
from bs4 import BeautifulSoup
import re
import time
import csv
import os
import pandas as pd

OUTPUT_FILE = "leads.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

LONDON_AREAS = [
    "marylebone-london",
    "city-of-london-london",
    "mayfair-london",
    "soho-london",
    "bloomsbury-london",
    "westminster-london",
    "holborn-london",
    "moorgate-london",
    "shoreditch-london",
    "kensington-london",
    "chelsea-london",
    "belgravia-london",
    "knightsbridge-london",
    "camden-london",
    "islington-london",
    "angel-london",
    "barbican-london",
    "bank-london",
    "london-bridge-london",
    "waterloo-london",
    "southwark-london",
    "vauxhall-london",
    "bermondsey-london",
    "greenwich-london",
    "canary-wharf-london",
    "stratford-london",
    "hackney-london",
    "brixton-london",
    "clapham-london",
    "wandsworth-london",
    "fulham-london",
    "hammersmith-london",
    "shepherds-bush-london",
    "notting-hill-london",
    "maida-vale-london",
    "st-johns-wood-london",
    "hampstead-london",
    "highgate-london",
    "muswell-hill-london",
    "finchley-london",
    "barnet-london",
    "edgware-london",
    "harrow-london",
    "uxbridge-london",
    "ealing-london",
    "acton-london",
    "richmond-london",
    "kingston-london",
    "croydon-london",
    "bromley-london",
]

session = requests.Session()
session.headers.update(HEADERS)
session.timeout = 20


def get_listings_page(area, page=1):
    url = f"https://www.thomsonlocal.com/search/dentists/{area}"
    if page > 1:
        url += f"/page-{page}"
    try:
        resp = session.get(url, timeout=20)
        if resp.status_code == 200:
            return resp.text
    except Exception:
        pass
    return None


def parse_listings(html, area):
    soup = BeautifulSoup(html, "html.parser")
    results = []

    for h2 in soup.find_all("h2", class_="businessName"):
        name = h2.get_text(strip=True)
        if not name or len(name) < 3:
            continue

        parent_a = h2.find_parent("a")
        profile_url = ""
        if parent_a and parent_a.get("href"):
            profile_url = "https://www.thomsonlocal.com" + parent_a.get("href")

        listing_div = h2.find_parent("div", class_="listContentWrapper")
        if not listing_div:
            listing_div = h2.find_parent("div")

        phone = ""
        if listing_div:
            phone_a = listing_div.find("a", href=lambda x: x and x.startswith("tel:"))
            if phone_a:
                phone = phone_a.get("href").replace("tel:", "").strip()

        results.append({
            "practice_name": name,
            "profile_url": profile_url,
            "phone": phone,
        })

    return results


def get_profile_details(profile_url):
    try:
        resp = session.get(profile_url, timeout=20)
        if resp.status_code != 200:
            return "", "", ""
    except Exception:
        return "", "", ""

    soup = BeautifulSoup(resp.text, "html.parser")

    website = ""
    same_as = soup.find("a", itemprop="sameAs")
    if same_as and same_as.get("href"):
        website = same_as.get("href").strip()
    if not website:
        webpage_btn = soup.find("a", class_="webpageButton")
        if webpage_btn and webpage_btn.get("href"):
            website = webpage_btn.get("href").strip()

    street = ""
    city = ""
    postcode = ""
    street_tag = soup.find("span", itemprop="streetAddress")
    if street_tag:
        street = street_tag.get_text(strip=True)
    city_tag = soup.find("span", itemprop="addressLocality")
    if city_tag:
        city = city_tag.get_text(strip=True)
    postcode_tag = soup.find("span", itemprop="postalCode")
    if postcode_tag:
        postcode = postcode_tag.get_text(strip=True)

    address_parts = [p for p in [street, city, postcode] if p]
    address = ", ".join(address_parts)

    phone = ""
    phone_tag = soup.find("p", itemprop="telephone")
    if phone_tag:
        phone = phone_tag.get_text(strip=True)

    return website, address, phone


def load_existing_leads():
    existing = set()
    if os.path.exists(OUTPUT_FILE):
        try:
            df = pd.read_csv(OUTPUT_FILE)
            if "practice_name" in df.columns:
                existing = set(df["practice_name"].dropna().str.lower().str.strip().tolist())
        except Exception:
            pass
    return existing


def save_leads(leads):
    file_exists = os.path.exists(OUTPUT_FILE) and os.path.getsize(OUTPUT_FILE) > 0
    fieldnames = ["practice_name", "website", "phone", "address", "services"]

    existing = load_existing_leads()
    new_count = 0

    with open(OUTPUT_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()

        for lead in leads:
            if lead["practice_name"].lower().strip() not in existing:
                writer.writerow({
                    "practice_name": lead.get("practice_name", ""),
                    "website": lead.get("website", ""),
                    "phone": lead.get("phone", ""),
                    "address": lead.get("address", ""),
                    "services": lead.get("services", ""),
                })
                existing.add(lead["practice_name"].lower().strip())
                new_count += 1

    return new_count


def find_dentists(max_areas=5, fetch_details=True):
    print(f"Searching Thomson Local for London dentists...")
    print(f"Areas to scan: {max_areas}")
    print()

    all_leads = []
    seen_names = set()

    for i, area in enumerate(LONDON_AREAS[:max_areas]):
        print(f"[{i+1}/{max_areas}] Scanning {area.replace('-', ' ').title()}...")

        html = get_listings_page(area)
        if not html:
            print("  Failed to load page, skipping")
            continue

        listings = parse_listings(html, area)
        print(f"  Found {len(listings)} listings")

        for listing in listings:
            name = listing["practice_name"]
            if name.lower().strip() in seen_names:
                continue
            seen_names.add(name.lower().strip())

            website = ""
            address = listing.get("address", "")
            phone = listing.get("phone", "")

            if fetch_details and listing.get("profile_url"):
                print(f"  Getting details for {name}...")
                website, profile_address, profile_phone = get_profile_details(listing["profile_url"])
                if profile_address:
                    address = profile_address
                if profile_phone:
                    phone = profile_phone
                time.sleep(1)

            if not address:
                area_name = area.replace("-", " ").title()
                address = f"{area_name}, London"

            all_leads.append({
                "practice_name": name,
                "website": website,
                "phone": phone,
                "address": address,
                "services": "",
            })

        time.sleep(2)

    new_count = save_leads(all_leads)
    total = len(all_leads)

    print(f"\nScan complete!")
    print(f"  Found: {total} dentist listings")
    print(f"  New leads added: {new_count}")
    print(f"  With websites: {sum(1 for l in all_leads if l['website'])}")
    print(f"  Saved to: {OUTPUT_FILE}")

    return all_leads


if __name__ == "__main__":
    import sys
    max_areas = 5
    fetch_details = True

    for arg in sys.argv[1:]:
        if arg.startswith("--areas="):
            max_areas = int(arg.split("=")[1])
        elif arg == "--quick":
            fetch_details = False
            max_areas = 2
        elif arg == "--full":
            max_areas = len(LONDON_AREAS)

    find_dentists(max_areas=max_areas, fetch_details=fetch_details)
