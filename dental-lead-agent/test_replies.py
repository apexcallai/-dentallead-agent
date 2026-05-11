import imaplib
import email
import os
from datetime import datetime, timedelta
import pandas as pd
from dotenv import load_dotenv
import re

load_dotenv()

gmail = os.getenv('GMAIL_USER')
password = os.getenv('GMAIL_APP_PASSWORD')

print('Connecting to Gmail...')
mail = imaplib.IMAP4_SSL('imap.gmail.com')
mail.login(gmail, password)
print('Connected!')

mail.select('INBOX')
since_date = (datetime.now() - timedelta(days=7)).strftime('%d-%b-%Y')
status, messages = mail.search(None, f'SINCE {since_date}')
print(f'Found {len(messages[0].split())} emails in last 7 days')

sent_df = pd.read_csv('sent_log.csv')
sent_emails = set(sent_df['email'].str.lower().str.strip().tolist())
print(f'Tracking {len(sent_emails)} dentist emails')

email_ids = messages[0].split()[-30:]
found = []

for eid in email_ids:
    status, msg_data = mail.fetch(eid, '(RFC822)')
    msg = email.message_from_bytes(msg_data[0][1])
    from_addr = msg.get('From', '')
    subject = msg.get('Subject', '')
    
    for se in sent_emails:
        if se in from_addr.lower():
            print(f'FOUND: {from_addr}')
            print(f'  Subject: {subject}')
            found.append({'email': from_addr, 'subject': subject})
            break

print(f'\nTotal replies found: {len(found)}')

if found:
    print('\nSaving to replies_log.csv...')
    df = pd.DataFrame(found)
    df.to_csv('replies_log.csv', index=False)
    print('Saved!')

mail.logout()