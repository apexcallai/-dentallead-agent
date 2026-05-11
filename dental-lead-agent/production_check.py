import logging
import sys
import os

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'{LOG_DIR}/app.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def validate_environment():
    from dotenv import load_dotenv
    load_dotenv()
    
    errors = []
    warnings = []
    
    groq_key = os.getenv("GROQ_API_KEY", "")
    if not groq_key or groq_key.startswith("your_"):
        errors.append("GROQ_API_KEY is not set in .env")
    
    gmail_user = os.getenv("GMAIL_USER", "")
    if not gmail_user or gmail_user.startswith("your_"):
        warnings.append("GMAIL_USER is not set - cannot send emails")
    
    gmail_pass = os.getenv("GMAIL_APP_PASSWORD", "")
    if not gmail_pass or gmail_pass.startswith("your_"):
        warnings.append("GMAIL_APP_PASSWORD is not set - cannot send emails")
    
    if errors:
        logger.error("Environment validation failed:")
        for e in errors:
            logger.error(f"  - {e}")
        return False
    
    if warnings:
        logger.warning("Environment warnings:")
        for w in warnings:
            logger.warning(f"  - {w}")
    
    logger.info("Environment validation passed")
    return True

def check_dependencies():
    required = ['pandas', 'requests', 'bs4', 'groq', 'streamlit', 'dotenv']
    missing = []
    
    for module in required:
        try:
            __import__(module)
        except ImportError:
            missing.append(module)
    
    if missing:
        logger.error(f"Missing dependencies: {', '.join(missing)}")
        logger.info("Run: pip install -r requirements.txt")
        return False
    
    logger.info("All dependencies available")
    return True

if __name__ == "__main__":
    logger.info("=" * 50)
    logger.info("Dental Lead Gen Agent - Production Check")
    logger.info("=" * 50)
    
    if not check_dependencies():
        sys.exit(1)
    
    if not validate_environment():
        sys.exit(1)
    
    logger.info("System ready!")
    logger.info("Run: python -m streamlit run app.py")