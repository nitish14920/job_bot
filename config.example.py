# ============================================================
#  JOB APPLICATION BOT — CONFIGURATION
#  Copy this file to config.py and fill in your details
# ============================================================

# ---------- YOUR CREDENTIALS ----------
NAUKRI_EMAIL    = "your_email@gmail.com"
NAUKRI_PASSWORD = "your_naukri_password"

# ---------- JOB SEARCH PREFERENCES ----------
JOB_TITLES = [
    "Frontend Developer",
    "React js",
]

EXPERIENCE_YEARS = 3          # Your total experience in years
MIN_SALARY       = 1200000    # Minimum CTC in INR
MAX_JOBS_PER_RUN = 30         # Max applications per session

# ---------- YOUR PROFILE ----------
PHONE_NUMBER  = "9999999999"
CURRENT_CTC   = "10 LPA"
EXPECTED_CTC  = "15 LPA"
NOTICE_PERIOD = "Immediate"   # e.g. "Immediate", "15 days", "30 days"

RESUME_PATH   = "/path/to/your/Resume.pdf"

# ---------- BOT BEHAVIOUR ----------
MIN_DELAY = 2   # Minimum seconds between actions
MAX_DELAY = 5   # Maximum seconds between actions
HEADLESS  = False  # Set True to run browser in background

# ---------- FILTERS ----------
SKIP_KEYWORDS = ["intern", "internship", "trainee", "fresher"]

REQUIRED_KEYWORDS = ["developer", "engineer", "frontend", "front-end", "front end", "react", "next", "vue", "software", "fullstack", "full stack", "ui"]
