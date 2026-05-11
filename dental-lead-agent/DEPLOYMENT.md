# Deployment Configuration for Dental Lead Gen Agent

## Local Production Run

```bash
# 1. Validate environment
python production_check.py

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the dashboard
python -m streamlit run app.py --server.port 8501 --server.headless true
```

---

## Cloud Deployment Options

### Option 1: Streamlit Cloud (Recommended - Free)

1. Push your code to GitHub
2. Go to https://share.streamlit.io
3. Connect your GitHub repo
4. Set environment variables in Streamlit Cloud dashboard:
   - GROQ_API_KEY
   - GMAIL_USER
   - GMAIL_APP_PASSWORD
   - FROM_NAME (optional)
   - FROM_COMPANY

### Option 2: Hugging Face Spaces (Free)

1. Go to https://huggingface.co/spaces
2. Create new Space (Streamlit)
3. Upload your files
4. Set secrets in settings

### Option 3: Render (Free)

1. Connect GitHub to Render
2. Create new Web Service
3. Set build command: `pip install -r requirements.txt`
4. Set start command: `streamlit run app.py --server.port $PORT`

---

## Environment Variables for Production

Create a `.env` file:

```env
GROQ_API_KEY=your_groq_api_key
GMAIL_USER=your_email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password
FROM_NAME=
FROM_COMPANY=APEXCALL AI
```

---

## Getting Your Keys

### Groq API Key:
1. Go to https://console.groq.com/
2. Sign up (free)
3. Create API key
4. Copy to GROQ_API_KEY

### Gmail App Password:
1. Go to Google Account → Security
2. Enable 2-Step Verification
3. Search "App Passwords"
4. Create new password for "Mail"
5. Copy 16-character password (no spaces)

---

## Production Checklist

- [ ] Valid Groq API key
- [ ] Valid Gmail app password
- [ ] Tested email sending
- [ ] Checked email deliverability
- [ ] Reviewed generated emails
- [ ] Set up monitoring (optional)
- [ ] Backup .env file (don't commit to git)

---

## Notes for Production Use

1. Gmail has daily limits (~200 emails/day)
2. Warm up new Gmail accounts gradually
3. Monitor email open rates
4. Update email content periodically
5. Keep .env file secure - never commit to git