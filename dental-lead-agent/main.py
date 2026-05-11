import os
import sys
import time
import pandas as pd
from dotenv import load_dotenv

load_dotenv()


def check_file(filepath, description):
    if not os.path.exists(filepath):
        print(f"  [MISSING] {description}: {filepath}")
        return False
    try:
        df = pd.read_csv(filepath)
        if df.empty:
            print(f"  [EMPTY] {description}: {filepath}")
            return False
        print(f"  [OK] {description}: {filepath} ({len(df)} rows)")
        return True
    except Exception as e:
        print(f"  [ERROR] {description}: {filepath} - {e}")
        return False


def check_env():
    required = ["GROQ_API_KEY", "GMAIL_USER", "GMAIL_APP_PASSWORD"]
    all_ok = True
    for key in required:
        val = os.getenv(key, "")
        if not val or val.startswith("your_"):
            print(f"  [MISSING] {key} not set in .env")
            all_ok = False
        else:
            print(f"  [OK] {key} is set")
    return all_ok


def run_step(step_name, module_name, function_name):
    print(f"\n{'='*50}")
    print(f"STEP: {step_name}")
    print(f"{'='*50}\n")
    try:
        module = __import__(module_name)
        func = getattr(module, function_name)
        func()
        return True
    except Exception as e:
        print(f"\nERROR in {step_name}: {e}")
        return False


def main():
    print("=" * 50)
    print("  DENTAL LEAD GEN AGENT - FULL PIPELINE")
    print("=" * 50)

    mode = "full"
    if len(sys.argv) > 1:
        mode = sys.argv[1]

    print(f"\nMode: {mode}")
    print(f"\nChecking prerequisites...\n")

    has_leads = check_file("leads.csv", "Dentist leads input")

    if mode != "scrape":
        has_qualified = check_file("qualified_leads.csv", "Qualified leads with emails")
        has_queue = check_file("email_queue.csv", "Email queue ready to send")

    print(f"\nChecking .env configuration...\n")
    env_ok = check_env()

    if mode == "full":
        if not has_leads:
            print("\nNo leads.csv found. Add dentist data first.")
            print("Format: practice_name,website,phone,address,services")
            return

        print("\nStarting full pipeline...\n")

        if run_step("Step 1: Extract Emails", "scrape_emails", "process_leads"):
            if run_step("Step 2: Generate Emails", "generate_emails", "generate_emails"):
                print("\n" + "=" * 50)
                print("  EMAILS GENERATED SUCCESSFULLY")
                print("=" * 50)
                print("\nTo review emails (dry run):")
                print("  python send_emails.py")
                print("\nTo actually send:")
                print("  python send_emails.py --send")
                print("\nTo run just one step:")
                print("  python main.py scrape    - Extract emails only")
                print("  python main.py generate  - Generate emails only")
                print("  python main.py send      - Send emails (dry run)")
                print("  python main.py send --send - Send emails (real)")

    elif mode == "scrape":
        run_step("Extract Emails from Websites", "scrape_emails", "process_leads")

    elif mode == "generate":
        run_step("Generate Personalized Emails", "generate_emails", "generate_emails")

    elif mode == "send":
        from send_emails import send_emails
        dry_run = "--send" not in sys.argv
        send_emails(dry_run=dry_run)

    elif mode == "status":
        print("\nPipeline Status:\n")
        check_file("leads.csv", "1. Raw leads")
        check_file("qualified_leads.csv", "2. Qualified leads (emails found)")
        check_file("email_queue.csv", "3. Email queue (AI written)")
        check_file("sent_log.csv", "4. Sent log")
        print()
        check_env()

    else:
        print(f"\nUnknown mode: {mode}")
        print("\nUsage:")
        print("  python main.py           - Run full pipeline")
        print("  python main.py scrape    - Extract emails only")
        print("  python main.py generate  - Generate emails only")
        print("  python main.py send      - Preview emails (dry run)")
        print("  python main.py send --send - Actually send emails")
        print("  python main.py status    - Check pipeline status")


if __name__ == "__main__":
    main()
