import streamlit as st
import pandas as pd
import os
import subprocess
import sys
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

def get_secret(key, default=""):
    """Get secret from Streamlit Cloud secrets or local .env"""
    try:
        if hasattr(st, 'secrets') and key in st.secrets:
            return st.secrets[key]
    except:
        pass
    return os.getenv(key, default)

st.set_page_config(page_title="Dental Lead Gen Agent", page_icon="🦷", layout="wide")

st.title("🦷 Dental Lead Gen Agent")
st.markdown("Find London dentists → Extract emails → AI writes cold emails → Send automatically")


def run_script(script_name, func_name):
    module = __import__(script_name)
    func = getattr(module, func_name)
    func()


def get_file_info(filepath):
    if not os.path.exists(filepath):
        return None
    try:
        df = pd.read_csv(filepath)
        return len(df)
    except Exception:
        return 0


def load_csv_preview(filepath, max_rows=10):
    if not os.path.exists(filepath):
        return None
    try:
        return pd.read_csv(filepath)
    except Exception:
        return None


status_cols = st.columns(4)
files = [
    ("leads.csv", "📋 Raw Leads", "Dentists to process"),
    ("qualified_leads.csv", "✉️ Emails Found", "With contact emails"),
    ("email_queue.csv", "✍️ Emails Written", "AI-generated & ready"),
    ("sent_log.csv", "📤 Sent", "Emails delivered"),
]

for i, (filepath, label, desc) in enumerate(files):
    with status_cols[i]:
        count = get_file_info(filepath)
        if count is not None:
            st.metric(label, count, help=desc)
        else:
            st.metric(label, "—", help=desc)

st.divider()

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Pipeline Controls")

    step0, step1, step2, step3 = st.columns(4)

    with step0:
        st.markdown("**Step 0: Find Dentists**")
        st.caption("Auto-scrape London dental directories")
        max_areas = st.number_input("Areas to scan", min_value=1, max_value=50, value=5, key="max_areas", help="More areas = more dentists but takes longer")
        if st.button("🔎 Find Dentists", width="stretch", key="find_dentists"):
            with st.spinner(f"Scanning {max_areas} London areas for dentists..."):
                from find_dentists import find_dentists
                results = find_dentists(max_areas=max_areas, fetch_details=True)
                with_website = sum(1 for r in results if r.get("website"))
                st.success(f"Found {len(results)} dentists ({with_website} with websites)!")
            st.rerun()

    with step1:
        st.markdown("**Step 1: Extract Emails**")
        st.caption("Visit dentist websites and find contact emails")
        if st.button("🔍 Scrape Emails", width="stretch", key="scrape"):
            with st.spinner("Scraping emails from dentist websites..."):
                run_script("scrape_emails", "process_leads")
                st.success("Email extraction complete!")
            st.rerun()

    with step2:
        st.markdown("**Step 2: Generate Emails**")
        st.caption("Groq AI writes personalized cold emails")
        if st.button("🤖 Generate Emails", width="stretch", key="generate"):
            groq_key = get_secret("GROQ_API_KEY", "")
            if not groq_key or groq_key.startswith("your_"):
                st.error("Set GROQ_API_KEY in .env file first!")
            else:
                with st.spinner("Groq AI writing personalized emails..."):
                    run_script("generate_emails", "generate_emails")
                    st.success("Email generation complete!")
            st.rerun()

    with step3:
        st.markdown("**Step 3: Send Emails**")
        st.caption("Send via Gmail SMTP")
        dry_run = st.checkbox("Dry run (preview only)", value=True, key="dryrun")
        if st.button("📤 Send Emails", width="stretch", key="send"):
            gmail_user = get_secret("GMAIL_USER", "")
            if not gmail_user or gmail_user.startswith("your_"):
                st.error("Set GMAIL_USER and GMAIL_APP_PASSWORD in .env file first!")
            else:
                with st.spinner("Sending emails..." if not dry_run else "Previewing emails..."):
                    from send_emails import send_emails
                    send_emails(dry_run=dry_run)
                    if dry_run:
                        st.success("Dry run complete! Uncheck to send for real.")
                    else:
                        st.success("Emails sent!")
            st.rerun()

    st.divider()

    st.subheader("📬 Replies Tracker")
    
    # Get stats
    sent_count = get_file_info("sent_log.csv") if os.path.exists("sent_log.csv") else 0
    
    sent_col1, sent_col2 = st.columns(2)
    with sent_col1:
        st.metric("Emails Sent", sent_count if sent_count else "—")
    with sent_col2:
        reply_count = 0
        if os.path.exists("replies_log.csv"):
            try:
                reply_df = pd.read_csv("replies_log.csv")
                reply_count = len(reply_df)
            except:
                pass
        st.metric("Replies Received", reply_count if reply_count > 0 else "0")
    
    st.caption("Check Gmail inbox for dentist replies to your cold emails")
    
    if st.button("🔄 Check for Replies", width="stretch"):
        with st.spinner("Connecting to Gmail and checking for replies..."):
            import check_replies
            check_replies.check_for_replies()
        st.rerun()
    
    # Show replies if any
    if os.path.exists("replies_log.csv"):
        try:
            replies_df = pd.read_csv("replies_log.csv")
            if not replies_df.empty:
                st.success(f"📩 {len(replies_df)} dentist replies found!")
                
                for i, row in replies_df.iterrows():
                    with st.expander(f"Reply from: {row.get('from_email', 'Unknown')[:40]}"):
                        st.write(f"**Subject:** {row.get('subject', '')}")
                        st.write(f"**Date:** {row.get('date', '')}")
                        st.write(f"**From:** {row.get('from_email', '')}")
            else:
                st.info("No replies yet. Keep waiting - dentists typically respond within a few days.")
        except Exception as e:
            st.warning("Unable to load replies. Try clicking 'Check for Replies'.")
    else:
        st.info("No replies tracked yet. Click 'Check for Replies' to scan your inbox.")

    st.divider()

    run_all_col1, run_all_col2 = st.columns([3, 1])
    with run_all_col1:
        st.markdown("**Run Full Pipeline**")
        st.caption("Find dentists → Scrape → Generate → Preview (dry run)")
    with run_all_col2:
        if st.button("🚀 Run All", width="stretch", key="runall"):
            groq_key = get_secret("GROQ_API_KEY", "")
            if not groq_key or groq_key.startswith("your_"):
                st.error("Set GROQ_API_KEY in .env first!")
            else:
                with st.spinner("Step 1/3: Finding dentists..."):
                    from find_dentists import find_dentists
                    find_dentists(max_areas=5, fetch_details=True)
                with st.spinner("Step 2/3: Scraping emails..."):
                    run_script("scrape_emails", "process_leads")
                with st.spinner("Step 3/3: Generating emails..."):
                    run_script("generate_emails", "generate_emails")
                st.success("Pipeline complete! Review emails in the panel →")
                st.rerun()

with col2:
    st.subheader("Configuration")

    groq_key = get_secret("GROQ_API_KEY", "")
    gmail_user = get_secret("GMAIL_USER", "")

    if groq_key and not groq_key.startswith("your_"):
        st.markdown("🟢 Groq API Key: **Set**")
    else:
        st.markdown("🔴 Groq API Key: **Missing**")

    if gmail_user and not gmail_user.startswith("your_"):
        st.markdown("🟢 Gmail: **Set**")
    else:
        st.markdown("🔴 Gmail: **Missing**")

    st.caption("Edit `.env` file to update credentials")

st.divider()

st.subheader("Data Preview")

preview_file = st.selectbox(
    "Select file to preview",
    ["leads.csv", "qualified_leads.csv", "email_queue.csv", "sent_log.csv"],
    key="preview_select",
)

df = load_csv_preview(preview_file)
if df is not None and not df.empty:
    st.dataframe(df, width="stretch", hide_index=True)
else:
    st.info(f"No data in {preview_file} yet. Run the pipeline steps above.")

st.divider()

st.subheader("Add Leads Manually")

with st.form("add_lead"):
    new_practice = st.text_input("Practice Name")
    new_website = st.text_input("Website URL", placeholder="https://www.example.com")
    new_phone = st.text_input("Phone", placeholder="020 1234 5678")
    new_address = st.text_input("Address", placeholder="123 High St, London")
    new_services = st.text_input("Services", placeholder="General Dentistry, Cosmetic")
    submitted = st.form_submit_button("Add Lead")

    if submitted and new_practice and new_website:
        file_exists = os.path.exists("leads.csv")
        with open("leads.csv", "a", newline="", encoding="utf-8") as f:
            import csv
            writer = csv.writer(f)
            if not file_exists or os.path.getsize("leads.csv") == 0:
                writer.writerow(["practice_name", "website", "phone", "address", "services"])
            writer.writerow([new_practice, new_website, new_phone, new_address, new_services])
        st.success(f"Added {new_practice}!")
        st.rerun()

st.divider()

st.subheader("🗑️ Data Management")

delete_col1, delete_col2, delete_col3, delete_col4 = st.columns(4)

files_to_delete = [
    ("leads.csv", "Raw Leads", delete_col1),
    ("qualified_leads.csv", "Emails Found", delete_col2),
    ("email_queue.csv", "Emails Written", delete_col3),
    ("sent_log.csv", "Sent Log", delete_col4),
]

for filepath, label, col in files_to_delete:
    exists = os.path.exists(filepath)
    with col:
        if exists:
            count = get_file_info(filepath)
            st.caption(f"{label}: {count} rows")
            if st.button(f"Delete {label}", key=f"del_{filepath}"):
                try:
                    os.remove(filepath)
                    st.success(f"Deleted {filepath}")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")
        else:
            st.caption(f"{label}: —")

st.divider()

with st.expander("⚠️ Delete ALL Data"):
    st.warning("This will delete ALL CSV files and reset the pipeline!")
    if st.button("Delete All Data", type="primary"):
        for fp in ["leads.csv", "qualified_leads.csv", "email_queue.csv", "sent_log.csv"]:
            try:
                if os.path.exists(fp):
                    os.remove(fp)
            except Exception:
                pass
        st.success("All data deleted!")
        st.rerun()
