import imaplib
import email
import os
from dotenv import load_dotenv

load_dotenv()
gmail = os.getenv('GMAIL_USER')
password = os.getenv('GMAIL_APP_PASSWORD')

mail = imaplib.IMAP4_SSL('imap.gmail.com')
mail.login(gmail, password)
mail.select('INBOX')

status, messages = mail.search(None, 'ALL')
email_ids = messages[0].split()[-10:]

print('Last 10 emails in inbox:')
for eid in email_ids:
    status, msg_data = mail.fetch(eid, '(RFC822)')
    msg = email.message_from_bytes(msg_data[0][1])
    print(f'From: {msg.get("From")}')
    print(f'Subject: {msg.get("Subject")}')
    print()

mail.logout()