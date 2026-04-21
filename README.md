# Naukri Job Application Bot

Automatically applies to Frontend Developer / React jobs on Naukri.com using Selenium.

## Features

- Auto-login with your Naukri credentials
- Searches all locations (pan-India)
- Skips "Apply on company website" jobs — only applies where Naukri hosts the form
- Fills application forms automatically (CTC, experience, notice period)
- Tracks applied jobs in `applied_jobs.json` to avoid re-applying
- Human-like delays to avoid detection

## Setup

### 1. Install dependencies

```bash
pip install selenium webdriver-manager
```

### 2. Configure

```bash
cp config.example.py config.py
```

Edit `config.py` with your Naukri credentials, job titles, and profile details.

### 3. Run

```bash
python main.py
```

## Files

```
├── main.py              — Entry point
├── naukri_bot.py        — Naukri automation logic
├── config.example.py    — Template config (copy to config.py)
├── config.py            — Your settings (git-ignored)
└── applied_jobs.json    — Applied jobs log (git-ignored)
```

## Tips

- Run once a day, max 30 applications per run
- Keep `HEADLESS = False` so the browser looks human
- If a CAPTCHA appears, solve it manually — the bot will wait
- Check `naukri_applications.log` to see what was applied to

## Disclaimer

For personal use only. Automation may violate platform Terms of Service. Use at your own discretion.
