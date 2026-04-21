"""
main.py — Auto-applies to jobs on Naukri
Usage: python main.py
"""

import json
import os
from datetime import datetime
import naukri_bot

APPLIED_LOG_FILE = "applied_jobs.json"


def load_applied_log():
    if os.path.exists(APPLIED_LOG_FILE):
        with open(APPLIED_LOG_FILE, "r") as f:
            return set(json.load(f))
    return set()


def save_applied_log(applied_log):
    with open(APPLIED_LOG_FILE, "w") as f:
        json.dump(list(applied_log), f, indent=2)


def main():
    print("\n" + "="*50)
    print("   NAUKRI JOB APPLICATION BOT")
    print("="*50)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("\nIMPORTANT:")
    print("  • Keep your computer awake during the run")
    print("  • Don't use the browser window the bot opens")
    print("  • If CAPTCHA appears, solve it manually\n")

    input("Press ENTER to start...")

    applied_log = load_applied_log()
    print(f"\nLoaded {len(applied_log)} previously applied jobs\n")

    try:
        count = naukri_bot.run(applied_log)
    except KeyboardInterrupt:
        print("\n\nStopped by user")
        count = 0
    finally:
        save_applied_log(applied_log)

    print("\n" + "="*50)
    print("FINAL REPORT")
    print("="*50)
    print(f"  Applied : {count} jobs")
    print(f"  Log     : {APPLIED_LOG_FILE}")
    print(f"  Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*50 + "\n")


if __name__ == "__main__":
    main()
