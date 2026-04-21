"""
naukri_bot.py — Auto-applies to jobs on Naukri.com
"""

import time
import random
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import (
    NoSuchElementException, TimeoutException, ElementClickInterceptedException
)
from webdriver_manager.chrome import ChromeDriverManager
import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [Naukri] %(levelname)s — %(message)s",
    handlers=[
        logging.FileHandler("naukri_applications.log"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger("naukri")


def human_delay(min_s=None, max_s=None):
    time.sleep(random.uniform(
        min_s or config.MIN_DELAY,
        max_s or config.MAX_DELAY
    ))


def human_type(element, text):
    element.clear()
    for char in text:
        element.send_keys(char)
        time.sleep(random.uniform(0.05, 0.15))


def get_driver():
    opts = Options()
    if config.HEADLESS:
        opts.add_argument("--headless=new")
    opts.add_argument("--start-maximized")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=opts
    )
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver


def login(driver):
    log.info("Opening Naukri...")
    driver.get("https://www.naukri.com/mnjuser/homepage")
    human_delay(3, 5)

    # Check if already logged in via Chrome profile
    if "mnjuser" in driver.current_url or "homepage" in driver.current_url:
        try:
            driver.find_element(By.CSS_SELECTOR, ".nI-gNb-drawer__bars, .nI-gNb-menu-wrpr")
            log.info("✅ Already logged into Naukri via Chrome profile")
            return True
        except NoSuchElementException:
            pass

    # Auto-login with credentials from config
    log.info("Attempting auto-login with credentials...")
    try:
        # Go directly to login page (avoids nav button click)
        driver.get("https://www.naukri.com/nlogin/login")
        human_delay(3, 4)

        wait = WebDriverWait(driver, 15)

        # Email field — Naukri uses id="usernameField"
        email_input = wait.until(EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "#usernameField, input[placeholder*='Email'], input[type='email']")
        ))
        human_type(email_input, config.NAUKRI_EMAIL)
        human_delay(0.5, 1)

        # Password field
        pwd_input = wait.until(EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "#passwordField, input[type='password']")
        ))
        human_type(pwd_input, config.NAUKRI_PASSWORD)
        human_delay(0.5, 1)

        # Click login button explicitly (more reliable than Enter key)
        login_btn = driver.find_element(
            By.CSS_SELECTOR, "button[type='submit'], .loginButton, button.btn-primary"
        )
        login_btn.click()
        human_delay(4, 6)

        if "mnjuser" in driver.current_url or "naukri.com" in driver.current_url and "nlogin" not in driver.current_url:
            log.info(f"✅ Auto-login successful — {driver.current_url}")
            return True
        else:
            log.warning(f"⚠️  Login may have failed — current URL: {driver.current_url}")

    except Exception as e:
        log.warning(f"⚠️  Auto-login failed: {e}")

    # Final fallback: manual login
    log.warning("⚠️  Please log in manually in the browser window")
    input(">>> Log in manually, then press ENTER to continue...")
    human_delay(2, 3)
    log.info("✅ Continuing with Naukri session")
    return True


def search_jobs(driver, title):
    """Search for jobs using Naukri search (all India)."""
    query = title.replace(" ", "-").lower()
    url = (
        f"https://www.naukri.com/{query}-jobs"
        f"?experience={config.EXPERIENCE_YEARS}"
        f"&jobAge=7"
    )
    driver.get(url)
    human_delay(4, 6)
    log.info(f"🔍 Searching: {title} (all locations) → {url}")


def get_job_listings(driver):
    """Extract job cards from search results."""
    wait = WebDriverWait(driver, 15)
    jobs = []

    # Wait for any job card to appear — try both old and new Naukri selectors
    CARD_SELECTORS = [
        "article.jobTuple",
        ".srp-jobtuple-wrapper article",
        ".cust-job-tuple",
        "div[class*='srp-jobtuple']",
        "article[data-job-id]",
    ]
    try:
        combined = ", ".join(CARD_SELECTORS)
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, combined)))
        human_delay(2, 3)
    except TimeoutException:
        log.warning(f"Timed out waiting for job cards. Page title: {driver.title!r}")
        log.warning(f"Current URL: {driver.current_url}")
        return jobs

    # Scroll to load lazy content
    for _ in range(3):
        driver.execute_script("window.scrollBy(0, 700)")
        human_delay(0.8, 1.5)

    # Find all cards using any matching selector
    cards = driver.find_elements(By.CSS_SELECTOR, ", ".join(CARD_SELECTORS))
    log.info(f"  Raw cards found: {len(cards)}")
    if not cards:
        # Dump first few article/div tags to help diagnose selector drift
        sample = driver.find_elements(By.CSS_SELECTOR, "article, div[data-job-id]")
        log.warning(f"  No cards matched. Sample elements on page: {[e.get_attribute('class') for e in sample[:5]]}")

    for card in cards:
        try:
            # Title — try multiple selectors
            title_el = None
            for sel in ["a.title", "a[class*='title']", ".row1 a", "a[title]"]:
                try:
                    title_el = card.find_element(By.CSS_SELECTOR, sel)
                    if title_el.text.strip():
                        break
                except NoSuchElementException:
                    continue
            if not title_el or not title_el.text.strip():
                continue

            # Company — try multiple selectors
            company_text = ""
            for sel in [".comp-name", "a.comp-name", ".companyInfo a", ".subTitle a", ".subTitle"]:
                try:
                    company_text = card.find_element(By.CSS_SELECTOR, sel).text.strip()
                    if company_text:
                        break
                except NoSuchElementException:
                    continue

            jobs.append({
                "title":   title_el.text.strip(),
                "company": company_text or "Unknown",
                "url":     title_el.get_attribute("href"),
            })
        except Exception:
            continue

    return jobs


def should_apply(job_title):
    title_lower = job_title.lower()
    if any(skip in title_lower for skip in config.SKIP_KEYWORDS):
        return False
    if not any(req in title_lower for req in config.REQUIRED_KEYWORDS):
        return False
    return True


def handle_apply_modal(driver):
    """Handle Naukri's apply modal / chatbot apply flow."""
    wait = WebDriverWait(driver, 10)
    max_steps = 6

    for step in range(max_steps):
        human_delay(1.5, 2.5)

        # ---- Fill text inputs ----
        try:
            inputs = driver.find_elements(By.CSS_SELECTOR, ".apply-popup input, .chatbot-flow input")
            for inp in inputs:
                if not inp.is_displayed():
                    continue
                val = inp.get_attribute("value") or ""
                if val.strip():
                    continue
                placeholder = (inp.get_attribute("placeholder") or "").lower()
                inp_type = inp.get_attribute("type") or "text"

                if "phone" in placeholder or "mobile" in placeholder:
                    human_type(inp, config.PHONE_NUMBER)
                elif "current" in placeholder and ("ctc" in placeholder or "salary" in placeholder):
                    human_type(inp, config.CURRENT_CTC)
                elif "expected" in placeholder and ("ctc" in placeholder or "salary" in placeholder):
                    human_type(inp, config.EXPECTED_CTC)
                elif "notice" in placeholder:
                    human_type(inp, config.NOTICE_PERIOD)
                elif "experience" in placeholder or "year" in placeholder:
                    human_type(inp, str(config.EXPERIENCE_YEARS))
                elif inp_type == "number":
                    human_type(inp, str(config.EXPERIENCE_YEARS))
        except Exception:
            pass

        # ---- Handle dropdowns ----
        try:
            selects = driver.find_elements(By.CSS_SELECTOR, ".apply-popup select, select[name]")
            for sel in selects:
                if not sel.is_displayed():
                    continue
                s = Select(sel)
                current = s.first_selected_option.text.lower()
                if current in ["select", "select notice period", ""]:
                    for opt in s.options[1:]:  # Skip placeholder
                        s.select_by_visible_text(opt.text)
                        break
        except Exception:
            pass

        # ---- Naukri Chatbot-style apply (newer UI) ----
        try:
            chat_inputs = driver.find_elements(By.CSS_SELECTOR, ".botInput input, .ssrc-chat input")
            for ci in chat_inputs:
                if ci.is_displayed():
                    placeholder = (ci.get_attribute("placeholder") or "").lower()
                    if "notice" in placeholder:
                        human_type(ci, "30")
                    elif "ctc" in placeholder or "salary" in placeholder:
                        human_type(ci, "18")
                    elif "experience" in placeholder:
                        human_type(ci, str(config.EXPERIENCE_YEARS))
                    ci.send_keys(Keys.RETURN)
                    human_delay(1, 2)
        except Exception:
            pass

        # ---- Click Apply / Submit / Next ----
        for btn_text in ["Apply", "Submit", "Next", "Send", "Proceed"]:
            try:
                btn = driver.find_element(
                    By.XPATH,
                    f"//button[normalize-space()='{btn_text}'] | "
                    f"//input[@value='{btn_text}']"
                )
                if btn.is_displayed() and btn.is_enabled():
                    btn.click()
                    human_delay(1.5, 2.5)
                    break
            except NoSuchElementException:
                continue

        # ---- Check for success message ----
        try:
            success_indicators = [
                ".success-msg", ".application-success",
                "[class*='success']", "[class*='applied']"
            ]
            for sel in success_indicators:
                els = driver.find_elements(By.CSS_SELECTOR, sel)
                for el in els:
                    if el.is_displayed() and any(
                        word in el.text.lower()
                        for word in ["applied", "success", "submitted", "thank"]
                    ):
                        log.info("  ✅ Application submitted!")
                        return True
        except Exception:
            pass

    return False


def apply_to_job(driver, job):
    """Open job page and apply."""
    log.info(f"  Applying: {job['title']} @ {job['company']}")

    # Open job in new tab to preserve search results
    driver.execute_script("window.open(arguments[0]);", job["url"])
    driver.switch_to.window(driver.window_handles[-1])
    human_delay(2, 4)

    wait = WebDriverWait(driver, 10)
    applied = False

    try:
        # Find Apply button
        apply_btn = wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR,
             "button#apply-button, .apply-btn, button.apply-button, "
             "a[data-ga-track*='Apply'], button[type='button'].btn-primary")
        ))

        btn_text = apply_btn.text.strip().lower()

        # Skip jobs that redirect to company website — can't auto-apply
        if "website" in btn_text or "company site" in btn_text or "external" in btn_text:
            log.info("  ⏭  External apply (company website) — skipping")
        elif "applied" in btn_text:
            log.info("  ⏭  Already applied to this job")
        else:
            apply_btn.click()
            human_delay(2, 3)
            # If a new tab opened (company website redirect), close it and skip
            if len(driver.window_handles) > 2:
                driver.switch_to.window(driver.window_handles[-1])
                driver.close()
                driver.switch_to.window(driver.window_handles[-1])
                log.info("  ⏭  Redirected to external site — skipping")
            else:
                applied = handle_apply_modal(driver)

    except TimeoutException:
        log.warning("  ⚠️  No Apply button found — skipping")
    except Exception as e:
        log.warning(f"  ⚠️  Error applying: {e}")
    finally:
        driver.close()
        driver.switch_to.window(driver.window_handles[0])
        human_delay(1, 2)

    return applied


def run(applied_log):
    """Main Naukri bot runner."""
    driver = get_driver()
    applied_count = 0

    try:
        if not login(driver):
            return applied_count

        for title in config.JOB_TITLES:
            if applied_count >= config.MAX_JOBS_PER_RUN:
                log.info(f"Reached max applications limit ({config.MAX_JOBS_PER_RUN})")
                return applied_count

            search_jobs(driver, title)
            jobs = get_job_listings(driver)
            log.info(f"  Found {len(jobs)} jobs")

            for job in jobs:
                if applied_count >= config.MAX_JOBS_PER_RUN:
                    break

                job_key = f"{job['title']}|{job['company']}"
                if job_key in applied_log:
                    log.info(f"  ⏭  Already applied: {job['title']} @ {job['company']}")
                    continue

                if not should_apply(job["title"]):
                    log.info(f"  🚫 Skipping (keyword filter): {job['title']}")
                    continue

                success = apply_to_job(driver, job)
                if success:
                    applied_count += 1
                    applied_log.add(job_key)
                    log.info(f"  📊 Total applied (Naukri): {applied_count}")

                human_delay(4, 8)

    except Exception as e:
        log.error(f"Unexpected error: {e}", exc_info=True)
    finally:
        driver.quit()

    return applied_count