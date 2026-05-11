import imaplib
import email
import os
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

REPLY_LOG = "replies_log.csv"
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


def get_gmail_connection():
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        return mail
    except Exception as e:
        print(f"Error connecting to Gmail: {e}")
        return None


def check_for_replies():
    if not GMAIL_USER or not GMAIL_APP_PASSWORD:
        print("Error: Gmail credentials not set")
        return

    if not os.path.exists(SENT_LOG):
        print("No sent log found. Send some emails first.")
        return

    sent_df = pd.read_csv(SENT_LOG)
    if sent_df.empty:
        print("No emails have been sent yet.")
        return

    sent_emails = set(sent_df["email"].str.lower().str.strip().tolist())
    print(f"Tracking {len(sent_emails)} sent email addresses...")

    mail = get_gmail_connection()
    if not mail:
        return

    try:
        mail.select("INBOX")
        
        since_date = (datetime.now() - timedelta(days=30)).strftime("%d-%b-%Y")
        status, messages = mail.search(None, f'SINCE {since_date}')
        
        if status != "OK":
            print("No messages found")
            return

        email_ids = messages[0].split()
        print(f"Checking {len(email_ids)} recent emails for replies...")

        replies = []
        
        for eid in email_ids[-50:]:
            try:
                status, msg_data = mail.fetch(eid, "(RFC822)")
                if status != "OK":
                    continue
                    
                msg = email.message_from_bytes(msg_data[0][1])
                
                from_addr = msg.get("From", "")
                reply_to = msg.get("In-Reply-To", "")
                references = msg.get("References", "")
                
                for sent_email in sent_emails:
                    if sent_email.lower() in from_addr.lower():
                        subject = msg.get("Subject", "")
                        date = msg.get("Date", "")
                        
                        if "auto" not in subject.lower() and "noreply" not in subject.lower():
                            print(f"\n*** REPLY FOUND ***")
                            print(f"From: {from_addr}")
                            print(f"Subject: {subject}")
                            print(f"Date: {date}")
                            
                            replies.append({
                                "from_email": from_addr,
                                "subject": subject,
                                "date": date,
                                "detected_at": datetime.now().isoformat()
                            })
                            
                        break
                        
            except Exception as e:
                continue

        if replies:
            save_replies(replies)
            print(f"\nSaved {len(replies)} new replies to {REPLY_LOG}")
        else:
            print("\nNo replies found yet.")
            
    except Exception as e:
        print(f"Error checking replies: {e}")
    finally:
        try:
            mail.close()
            mail.logout()
        except:
            pass


def save_replies(new_replies):
    existing = []
    if os.path.exists(REPLY_LOG):
        try:
            existing = pd.read_csv(REPLY_LOG).to_dict("records")
        except:
            existing = []

    existing_emails = set()
    for r in existing:
        existing_emails.add(r.get("from_email", "").lower())

    for reply in new_replies:
        if reply["from_email"].lower() not in existing_emails:
            existing.append(reply)

    df = pd.DataFrame(existing)
    df.to_csv(REPLY_LOG, index=False)


def show_replies():
    if not os.path.exists(REPLY_LOG):
        print("No replies logged yet.")
        return
    
    df = pd.read_csv(REPLY_LOG)
    if df.empty:
        print("No replies yet.")
        return
    
    print("\n" + "="*60)
    print("REPLIES FROM DENTISTS")
    print("="*60)
    
    for i, row in df.iterrows():
        print(f"\n[{i+1}] {row.get('from_email', 'Unknown')}")
        print(f"    Subject: {row.get('subject', '')}")
        print(f"    Date: {row.get('date', '')}")
    
    print(f"\nTotal replies: {len(df)}")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--show":
        show_replies()
    else:
        check_for_replies()