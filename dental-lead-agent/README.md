# Apexcall AI - Dental Lead Gen Agent

An AI-powered system that finds London dentists, extracts their contact info, generates personalized cold emails using Groq AI, and sends them via Gmail.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run locally
python -m streamlit run app.py
```

## Features

- 🔎 Find dentists from UK directories
- 📧 Extract emails from dentist websites  
- 🤖 AI-powered email generation (Groq)
- 📤 Send emails via Gmail SMTP
- 🔄 Track duplicates (won't send twice)
- 📬 Monitor replies from dentists

## Environment Variables

Create `.env` file with:
```
GROQ_API_KEY=your_groq_api_key
GMAIL_USER=your_email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password
FROM_COMPANY=APEXCALL AI
```

## Getting Your Keys

**Groq API Key:** https://console.groq.com/

**Gmail App Password:** 
1. Enable 2-Step Verification on Google Account
2. Search "App Passwords" 
3. Create password for "Mail"

## Configuration

The app automatically loads `.env` file. For Streamlit Cloud, add these as "Secrets" in the dashboard.

## Files

| File | Purpose |
|------|---------|
| app.py | Main dashboard |
| find_dentists.py | Find dentists from directories |
| scrape_emails.py | Extract emails from websites |
| generate_emails.py | AI generates cold emails |
| send_emails.py | Send via Gmail |
| check_replies.py | Check for dentist replies |

## License

MIT