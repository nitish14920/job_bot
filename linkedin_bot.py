"""
linkedin_bot.py — Auto-applies to LinkedIn Easy Apply jobs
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
    NoSuchElementException, TimeoutException,
    ElementClickInterceptedException, StaleElementReferenceException
)
from webdriver_manager.chrome import ChromeDriverManager
import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [LinkedIn] %(levelname)s — %(message)s",
    handlers=[
        logging.FileHandler("linkedin_applications.log"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger("linkedin")


def human_delay(min_s=None, max_s=None):
    time.sleep(random.uniform(
        min_s or config.MIN_DELAY,
        max_s or config.MAX_DELAY
    ))


def human_type(element, text):
    """Type text character by character like a human."""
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
    log.info("Attempting LinkedIn auto-login...")
    try:
        driver.get("https://www.linkedin.com/login")
        wait = WebDriverWait(driver, 10)

        email_input = wait.until(EC.visibility_of_element_located((By.ID, "username")))
        human_type(email_input, config.LINKEDIN_EMAIL)
        human_delay(0.5, 1)

        pwd_input = driver.find_element(By.ID, "password")
        human_type(pwd_input, config.LINKEDIN_PASSWORD)
        human_delay(0.5, 1)

        pwd_input.send_keys(Keys.RETURN)
        human_delay(4, 6)

        if "feed" in driver.current_url or "linkedin.com/in/" in driver.current_url:
            log.info("✅ LinkedIn login successful")
            return True

        log.warning(f"⚠️  Login may have failed — URL: {driver.current_url}")
    except Exception as e:
        log.warning(f"⚠️  Auto-login error: {e}")

    # Fallback: manual login
    log.warning("Please log in manually in the browser window")
    input(">>> Log in manually, then press ENTER to continue...")
    human_delay(2, 3)
    if "feed" in driver.current_url or "linkedin.com/in/" in driver.current_url:
        log.info("✅ LinkedIn login successful")
        return True
    log.error("❌ LinkedIn login failed")
    return False


def search_jobs(driver, title, location):
    """Search for Easy Apply jobs."""
    query = title.replace(" ", "%20")
    loc   = location.replace(" ", "%20")
    url = (
        f"https://www.linkedin.com/jobs/search/"
        f"?keywords={query}&location={loc}"
        f"&f_AL=true"           # Easy Apply filter
        f"&f_E=4"               # Mid-senior level
        f"&sortBy=DD"           # Most recent
    )
    driver.get(url)
    human_delay(3, 5)
    log.info(f"🔍 Searching: {title} in {location}")


def get_job_listings(driver):
    """Scroll and collect job cards — handles both authenticated and public LinkedIn DOM."""
    wait = WebDriverWait(driver, 15)
    jobs = []

    # Authenticated DOM uses jobs-search-results__list-item
    # Public DOM uses jobs-search__results-list (old selector — no longer used)
    LIST_SELECTORS = [
        "ul.jobs-search-results__list",
        "div.jobs-search-results-grid__list ul",
        "div.scaffold-layout__list-container ul",
    ]
    CARD_SELECTORS = [
        "li.jobs-search-results__list-item",
        "li.occludable-update",
    ]

    try:
        combined_list = ", ".join(LIST_SELECTORS)
        job_list = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, combined_list)))
        for _ in range(3):
            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", job_list)
            human_delay(1, 2)
    except TimeoutException:
        log.warning(f"Could not load job listings. URL: {driver.current_url}")
        log.warning(f"Page title: {driver.title!r}")
        return jobs

    cards = driver.find_elements(By.CSS_SELECTOR, ", ".join(CARD_SELECTORS))
    log.info(f"  Raw cards found: {len(cards)}")

    for card in cards:
        try:
            # Title + URL — authenticated selectors first
            title_el = None
            for sel in [
                "a.job-card-list__title--link",
                "a[class*='job-card-list__title']",
                "a[data-control-name='job_card_title']",
                ".job-card-container__link",
                "a[href*='/jobs/view/']",
            ]:
                try:
                    title_el = card.find_element(By.CSS_SELECTOR, sel)
                    if title_el.text.strip():
                        break
                except NoSuchElementException:
                    continue

            if not title_el or not title_el.text.strip():
                continue

            # Company
            company_text = ""
            for sel in [
                ".job-card-container__primary-description",
                ".job-card-container__company-name",
                "span[class*='primary-description']",
                ".artdeco-entity-lockup__subtitle span",
            ]:
                try:
                    company_text = card.find_element(By.CSS_SELECTOR, sel).text.strip()
                    if company_text:
                        break
                except NoSuchElementException:
                    continue

            url = title_el.get_attribute("href") or ""
            if not url or "/jobs/view/" not in url:
                continue

            jobs.append({
                "title":   title_el.text.strip(),
                "company": company_text or "Unknown",
                "url":     url.split("?")[0],  # strip tracking params
            })
        except Exception:
            continue

    return jobs


def should_apply(job_title):
    """Check if job title passes keyword filters."""
    title_lower = job_title.lower()
    if any(skip in title_lower for skip in config.SKIP_KEYWORDS):
        return False
    if not any(req in title_lower for req in config.REQUIRED_KEYWORDS):
        return False
    return True


def fill_easy_apply(driver):
    """
    Handle LinkedIn Easy Apply modal — multi-step form.
    Returns True if application submitted, False otherwise.
    """
    wait = WebDriverWait(driver, 10)
    max_steps = 8

    for step in range(max_steps):
        human_delay(1, 2)

        # ---- Handle phone number fields ----
        try:
            phone_fields = driver.find_elements(
                By.CSS_SELECTOR, "input[id*='phoneNumber'], input[name*='phone']"
            )
            for field in phone_fields:
                if field.is_displayed() and not field.get_attribute("value"):
                    human_type(field, config.PHONE_NUMBER)
        except Exception:
            pass

        # ---- Handle text/number inputs with labels ----
        try:
            inputs = driver.find_elements(By.CSS_SELECTOR, ".jobs-easy-apply-form-section__grouping input")
            for inp in inputs:
                if not inp.is_displayed():
                    continue
                val = inp.get_attribute("value")
                inp_type = inp.get_attribute("type") or ""
                label_text = ""
                try:
                    label_id = inp.get_attribute("id")
                    label_el = driver.find_element(By.CSS_SELECTOR, f"label[for='{label_id}']")
                    label_text = label_el.text.lower()
                except Exception:
                    pass

                if val:
                    continue  # already filled

                if "year" in label_text or "experience" in label_text:
                    human_type(inp, str(config.EXPERIENCE_YEARS))
                elif "salary" in label_text or "ctc" in label_text or "compensation" in label_text:
                    human_type(inp, config.EXPECTED_CTC.replace(" LPA", "00000").replace(".", ""))
                elif "notice" in label_text:
                    human_type(inp, config.NOTICE_PERIOD)
                elif inp_type == "number":
                    human_type(inp, str(config.EXPERIENCE_YEARS))
        except Exception:
            pass

        # ---- Handle dropdowns ----
        try:
            selects = driver.find_elements(By.CSS_SELECTOR, "select")
            for sel in selects:
                if not sel.is_displayed():
                    continue
                s = Select(sel)
                options = [o.text.lower() for o in s.options]
                # Try to pick sensible defaults
                for opt in s.options:
                    opt_text = opt.text.lower()
                    if any(x in opt_text for x in ["yes", "india", "current", "bachelor", "b.tech", "b.e"]):
                        s.select_by_visible_text(opt.text)
                        break
                    elif opt_text not in ["select an option", "please select", ""]:
                        s.select_by_visible_text(opt.text)
                        break
        except Exception:
            pass

        # ---- Handle radio buttons (Yes/No questions) ----
        try:
            radios = driver.find_elements(By.CSS_SELECTOR, "input[type='radio']")
            for radio in radios:
                if radio.is_displayed():
                    label_text = ""
                    try:
                        rid = radio.get_attribute("id")
                        lbl = driver.find_element(By.CSS_SELECTOR, f"label[for='{rid}']")
                        label_text = lbl.text.lower()
                    except Exception:
                        pass
                    if "yes" in label_text and not radio.is_selected():
                        radio.click()
                        human_delay(0.3, 0.7)
        except Exception:
            pass

        # ---- Check for Submit button ----
        try:
            submit_btn = driver.find_element(
                By.CSS_SELECTOR,
                "button[aria-label='Submit application'], button[data-easy-apply-next-button-label='Submit application']"
            )
            if submit_btn.is_displayed():
                submit_btn.click()
                human_delay(2, 3)
                log.info("  ✅ Application submitted!")
                # Close confirmation dialog
                try:
                    done_btn = wait.until(EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, "button[aria-label='Dismiss']")
                    ))
                    done_btn.click()
                except Exception:
                    pass
                return True
        except NoSuchElementException:
            pass

        # ---- Click Next / Continue ----
        try:
            next_btn = driver.find_element(
                By.CSS_SELECTOR,
                "button[aria-label='Continue to next step'], "
                "button[aria-label='Review your application'], "
                "button[data-easy-apply-next-button]"
            )
            if next_btn.is_displayed():
                next_btn.click()
                human_delay(1, 2)
                continue
        except NoSuchElementException:
            pass

        # ---- Review step ----
        try:
            review_btn = driver.find_element(
                By.XPATH, "//button[contains(., 'Review')]"
            )
            if review_btn.is_displayed():
                review_btn.click()
                human_delay(1, 2)
                continue
        except NoSuchElementException:
            pass

        break  # No more steps found

    log.warning("  ⚠️  Could not complete application — manual review needed")
    return False


def apply_to_job(driver, job):
    """Open a job and attempt Easy Apply."""
    log.info(f"  Applying: {job['title']} @ {job['company']}")
    driver.get(job["url"])
    human_delay(2, 4)

    wait = WebDriverWait(driver, 10)

    # Click Easy Apply button
    try:
        easy_apply_btn = wait.until(EC.element_to_be_clickable(
            (By.XPATH,
             "//button[contains(@aria-label,'Easy Apply') or contains(.,'Easy Apply')]")
        ))
        easy_apply_btn.click()
        human_delay(1.5, 3)
    except TimeoutException:
        log.warning("  ⚠️  No Easy Apply button found — skipping")
        return False

    return fill_easy_apply(driver)


def run(applied_log):
    """Main LinkedIn bot runner."""
    driver = get_driver()
    applied_count = 0

    try:
        if not login(driver):
            return applied_count

        for title in config.JOB_TITLES:
            for location in config.LOCATIONS:
                if applied_count >= config.MAX_JOBS_PER_RUN:
                    log.info(f"Reached max applications limit ({config.MAX_JOBS_PER_RUN})")
                    return applied_count

                search_jobs(driver, title, location)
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
                    applied_log.add(job_key)  # mark seen regardless of outcome
                    if success:
                        applied_count += 1
                        log.info(f"  📊 Total applied: {applied_count}")

                    human_delay(3, 7)  # Rest between applications

    except Exception as e:
        log.error(f"Unexpected error: {e}", exc_info=True)
    finally:
        driver.quit()

    return applied_count