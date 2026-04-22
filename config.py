import os
from dotenv import load_dotenv

load_dotenv()

# ---------- CREDENTIALS (loaded from .env) ----------
NAUKRI_EMAIL    = os.environ["NAUKRI_EMAIL"]
NAUKRI_PASSWORD = os.environ["NAUKRI_PASSWORD"]
PHONE_NUMBER    = os.environ["PHONE_NUMBER"]
RESUME_PATH     = os.environ["RESUME_PATH"]

# ---------- JOB SEARCH ----------
JOB_TITLES = [
    "Frontend Developer",
    "React js",
]

EXPERIENCE_YEARS = 3
MIN_SALARY       = 1200000   # Minimum CTC in INR
MAX_JOBS_PER_RUN = 30

# ---------- YOUR PROFILE ----------
CURRENT_CTC   = "10 LPA"
EXPECTED_CTC  = "15 LPA"
NOTICE_PERIOD = "Immediate"  # "Immediate", "15 days", "30 days"

# ---------- BOT BEHAVIOUR ----------
MIN_DELAY = 2
MAX_DELAY = 5
HEADLESS  = False

# ---------- FILTERS ----------
SKIP_KEYWORDS = ["intern", "internship", "trainee", "fresher"]

REQUIRED_KEYWORDS = [
    "developer", "engineer", "frontend", "front-end", "front end",
    "react", "next", "vue", "software", "fullstack", "full stack", "ui"
]
