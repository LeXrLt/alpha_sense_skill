import json
import os
import sys
import time
import argparse
import traceback
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(PROJECT_DIR, ".env"))

OUTPUT_DIR = os.getenv("ALPHA_SENSE_OUTPUT_DIR", os.path.join(PROJECT_DIR, "output"))
SCREENSHOT_DIR = os.path.join(PROJECT_DIR, "screenshots")
CHROME_PROFILE_DIR = os.path.join(PROJECT_DIR, "chrome_profile")

EMAIL = os.getenv("ALPHA_SENSE_EMAIL")
PASSWORD = os.getenv("ALPHA_SENSE_PASSWORD")
SPA_LOAD_WAIT = int(os.getenv("ALPHA_SENSE_SPA_WAIT", "30"))
DEBUG = os.getenv("ALPHA_SENSE_DEBUG", "false").lower() in ("true", "1", "yes")


def ensure_dirs():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)


def ss(driver, name):
    if not DEBUG:
        return
    path = os.path.join(SCREENSHOT_DIR, f"{name}.png")
    driver.save_screenshot(path)
    print(f"  [screenshot] {path}")


def save_html(driver, name):
    if not DEBUG:
        return
    path = os.path.join(PROJECT_DIR, f"{name}.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(driver.page_source)
    print(f"  [html] {path}")


def create_driver(download_dir):
    """Create Chrome driver with download directory configured."""
    os.makedirs(download_dir, exist_ok=True)
    os.makedirs(CHROME_PROFILE_DIR, exist_ok=True)

    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--headless=new")
    chrome_options.binary_location = "/usr/bin/chromium"
    # Persist browser profile (localStorage, cookies, etc.) to avoid re-login
    chrome_options.add_argument(f"--user-data-dir={CHROME_PROFILE_DIR}")

    prefs = {
        "download.default_directory": download_dir,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
        "plugins.always_open_pdf_externally": True,
    }
    chrome_options.add_experimental_option("prefs", prefs)

    service = Service("/usr/bin/chromedriver")
    driver = webdriver.Chrome(service=service, options=chrome_options)

    # CDP download behavior for headless
    driver.execute_cdp_cmd("Page.setDownloadBehavior", {
        "behavior": "allow",
        "downloadPath": download_dir,
    })

    return driver


def is_logged_in(driver):
    """Check if we're already logged in by navigating to gensearch.
    With --user-data-dir, localStorage persists Auth0 refresh_token,
    so the browser can auto-refresh the session without re-login."""
    print("[auth] Checking if already logged in (persistent profile)...")
    driver.get("https://research.alpha-sense.com/gensearch")
    time.sleep(8)
    url = driver.current_url
    print(f"[auth] URL: {url}")
    if "login" not in url.lower() and "auth" not in url.lower():
        print("[auth] Already logged in! (Auth0 refresh_token in localStorage)")
        return True
    print("[auth] Not logged in, need to authenticate.")
    return False


def do_login(driver):
    print("[login] Starting login flow...")
    driver.get("https://research.alpha-sense.com/")
    time.sleep(5)

    url = driver.current_url
    print(f"[login] Current URL: {url}")
    if "login" not in url.lower() and "auth" not in url.lower():
        print("[login] Already logged in!")
        return True

    email_input = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, "input[name='username']"))
    )
    email_input.clear()
    email_input.send_keys(EMAIL)
    print(f"[login] Entered email.")
    time.sleep(1)

    try:
        btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Continue')]"))
        )
        btn.click()
    except Exception:
        email_input.send_keys(Keys.RETURN)
    time.sleep(3)

    pw_input = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, "input[type='password']"))
    )
    pw_input.clear()
    pw_input.send_keys(PASSWORD)
    print("[login] Entered password.")
    time.sleep(1)

    try:
        btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Log In')]"))
        )
        btn.click()
    except Exception:
        pw_input.send_keys(Keys.RETURN)

    print("[login] Waiting for login to complete...")
    time.sleep(10)
    print(f"[login] URL: {driver.current_url}")

    if "login" in driver.current_url.lower() or "auth" in driver.current_url.lower():
        print("[login] LOGIN FAILED!")
        ss(driver, "login_failed")
        return False

    print("[login] Login successful! (profile persisted for next time)")
    return True


def wait_for_spa(driver):
    """Wait for the SPA main content to render (needs ~30s after login)."""
    print(f"[spa] Waiting {SPA_LOAD_WAIT}s for SPA to fully render...")
    # Wait for the TipTap editor (Ask AlphaSense input) to appear
    try:
        WebDriverWait(driver, SPA_LOAD_WAIT).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div[data-testid='rich-chat-input-editor']")
            )
        )
        print("[spa] Chat input editor found, SPA is ready.")
    except Exception:
        # Fallback: just wait the full time
        print("[spa] Chat input not found via testid, waiting extra...")
        time.sleep(15)
    time.sleep(3)
    ss(driver, "spa_ready")
    print(f"[spa] URL: {driver.current_url}")


def click_new_thread(driver):
    """Click the 'New Thread' button in the left sidebar."""
    print("[thread] Clicking 'New Thread'...")

    # The button is a MUI ListItemButton containing <p>New Thread</p>
    selectors = [
        (By.XPATH, "//p[contains(text(),'New Thread')]/ancestor::div[contains(@class,'MuiListItemButton')]"),
        (By.XPATH, "//p[contains(text(),'New Thread')]/ancestor::div[@role='button']"),
        (By.XPATH, "//p[text()='New Thread']/parent::*"),
        (By.XPATH, "//*[contains(text(),'New Thread')]"),
    ]

    for by, sel in selectors:
        try:
            elements = driver.find_elements(by, sel)
            for el in elements:
                if el.is_displayed():
                    print(f"[thread] Found: tag={el.tag_name}, text='{el.text.strip()[:40]}'")
                    el.click()
                    time.sleep(3)
                    ss(driver, "after_new_thread")
                    print("[thread] Clicked 'New Thread'.")
                    return True
        except Exception:
            pass

    print("[thread] 'New Thread' not found. Dumping visible buttons...")
    for btn in driver.find_elements(By.CSS_SELECTOR, "button, [role='button']"):
        try:
            if btn.is_displayed() and btn.text.strip():
                print(f"  {btn.tag_name}: '{btn.text.strip()[:60]}'")
        except Exception:
            pass
    ss(driver, "new_thread_not_found")
    return False


def send_search_query(driver, keyword):
    """Type keyword into the TipTap ProseMirror editor and press Enter."""
    print(f"[search] Typing '{keyword}' into the chat input...")

    # The input is: div[contenteditable='true'][data-testid='rich-chat-input-editor']
    editor = None
    try:
        editor = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "div[data-testid='rich-chat-input-editor']")
            )
        )
    except Exception:
        # Fallback: any contenteditable with ProseMirror class
        try:
            editor = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, "div.ProseMirror[contenteditable='true']")
                )
            )
        except Exception:
            pass

    if not editor:
        print("[search] Could not find chat editor! Dumping visible inputs...")
        for el in driver.find_elements(By.CSS_SELECTOR, "input, textarea, [contenteditable]"):
            try:
                if el.is_displayed():
                    print(f"  {el.tag_name}: type={el.get_attribute('type')}, ce={el.get_attribute('contenteditable')}")
            except Exception:
                pass
        ss(driver, "no_editor")
        save_html(driver, "no_editor_page")
        return False

    # Click the editor to focus it
    editor.click()
    time.sleep(0.5)

    # Use ActionChains to type into ProseMirror contenteditable
    actions = ActionChains(driver)
    actions.send_keys(keyword)
    actions.perform()
    time.sleep(1)
    ss(driver, "keyword_entered")
    print(f"[search] Keyword entered. Pressing Enter...")

    actions = ActionChains(driver)
    actions.send_keys(Keys.RETURN)
    actions.perform()
    time.sleep(2)
    ss(driver, "after_enter")
    print(f"[search] Enter pressed. URL: {driver.current_url}")
    return True


def wait_for_results(driver, timeout=120):
    """Wait for the 'Results' tab/section to appear with items."""
    print(f"[results] Waiting for results to load (up to {timeout}s)...")

    for i in range(timeout // 5):
        time.sleep(5)

        # Check for doc-list-row-item elements (the actual result items)
        items = find_result_items(driver)
        if items:
            print(f"[results] Found {len(items)} result items after {(i+1)*5}s.")
            ss(driver, "results_loaded")
            return True

        # Also check for "Results" heading as a secondary signal
        try:
            results_heading = driver.find_elements(By.XPATH, "//span[text()='Results']")
            if results_heading:
                # Results heading is there but items not yet loaded, wait more
                print(f"[results] Results heading found, waiting for items... ({(i+1)*5}s)")
            else:
                print(f"[results] Waiting... ({(i+1)*5}s)")
        except Exception:
            print(f"[results] Waiting... ({(i+1)*5}s)")

        if (i + 1) % 4 == 0:
            ss(driver, f"waiting_results_{(i+1)*5}s")

    print("[results] Timeout waiting for results.")
    ss(driver, "results_timeout")
    save_html(driver, "results_timeout_page")
    return False


def find_result_items(driver):
    """Find clickable result items in the Results panel."""
    def safe_visible(elements):
        """Filter visible elements, handling stale references."""
        result = []
        for el in elements:
            try:
                if el.is_displayed():
                    result.append(el)
            except Exception:
                pass
        return result

    # Primary selector: data-testid='doc-list-row-item'
    items = driver.find_elements(By.CSS_SELECTOR, "[data-testid='doc-list-row-item']")
    visible = safe_visible(items)
    if visible:
        return visible

    # Fallback selectors
    fallback = [
        "[data-testid*='result-item']",
        "[data-testid*='search-result']",
        "div[class*='MuiResultListItemButton']",
    ]
    for sel in fallback:
        items = driver.find_elements(By.CSS_SELECTOR, sel)
        visible = safe_visible(items)
        if visible:
            return visible

    return []


def wait_for_download_complete(download_dir, files_before, timeout=45):
    """Wait until a new file appears and is fully downloaded."""
    for i in range(timeout):
        time.sleep(1)
        try:
            current = set(os.listdir(download_dir))
        except Exception:
            continue
        new_files = current - files_before
        # Filter out partial downloads
        partial = {f for f in new_files if f.endswith(".crdownload") or f.endswith(".tmp")}
        complete = {f for f in new_files if not f.endswith(".crdownload") and not f.endswith(".tmp")}
        if complete:
            return complete
        if partial and i % 10 == 9:
            print(f"[download] Still downloading... ({list(partial)})")
    return set()


def load_manifest(download_dir):
    """Load the download manifest (set of already-downloaded file names)."""
    manifest_path = os.path.join(download_dir, ".downloaded_manifest.json")
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            pass
    return set()


def save_manifest(download_dir, manifest):
    """Persist the download manifest."""
    manifest_path = os.path.join(download_dir, ".downloaded_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(sorted(manifest), f, ensure_ascii=False, indent=2)


def download_results(driver, download_dir, count=10):
    """Click each result, wait for doc load, click Download."""
    print(f"\n{'='*60}")
    print(f"[download] Starting download of {count} results...")
    print(f"{'='*60}")

    # Load manifest of previously downloaded files for incremental mode
    manifest = load_manifest(download_dir)
    if manifest:
        print(f"[download] Incremental mode: {len(manifest)} file(s) already downloaded previously.")

    items = find_result_items(driver)
    if not items:
        print("[download] No result items found! Saving page for debug...")
        ss(driver, "no_result_items")
        save_html(driver, "no_result_items_page")
        # Try to dump all visible text to help diagnose
        body = driver.find_element(By.TAG_NAME, "body").text
        print(f"[download] Body text (first 2000 chars):\n{body[:2000]}")
        return 0

    downloaded = 0
    skipped = 0
    files_before = set(os.listdir(download_dir))

    for idx in range(min(count, len(items))):
        print(f"\n--- Downloading result {idx+1}/{count} ---")

        # Re-fetch items each time (DOM refreshes on click, elements go stale)
        try:
            items = find_result_items(driver)
        except Exception:
            time.sleep(2)
            items = find_result_items(driver)
        if idx >= len(items):
            print(f"[download] Only {len(items)} items available.")
            break

        item = items[idx]
        try:
            item_text = item.text.strip().replace('\n', ' ')[:80]
        except Exception:
            item_text = f"(item {idx+1})"
        print(f"[download] Clicking: '{item_text}'")

        try:
            # Dismiss any blocking dialogs first
            dismiss_dialogs(driver)
            time.sleep(0.5)

            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", item)
            time.sleep(0.5)
            item.click()
            time.sleep(5)
            ss(driver, f"result_{idx+1}_clicked")

            # Wait for document viewer to load
            print("[download] Waiting for document to load...")
            time.sleep(5)
            ss(driver, f"result_{idx+1}_doc")

            # Find and click the Download button
            dl_btn = find_download_button(driver)
            if dl_btn:
                print("[download] Clicking download button...")
                dl_btn.click()
                time.sleep(2)

                # Handle the Download Confirmation dialog
                handle_download_confirmation(driver)
                time.sleep(3)

                # Wait for file to appear
                new_files = wait_for_download_complete(download_dir, files_before, timeout=30)
                if new_files:
                    # Check if any of the new files were already in the manifest
                    truly_new = set()
                    for fname in new_files:
                        if fname in manifest:
                            print(f"[download] ⏭ Skipped (already downloaded): {fname}")
                            skipped += 1
                        else:
                            truly_new.add(fname)
                            manifest.add(fname)

                    if truly_new:
                        print(f"[download] \u2713 Downloaded: {truly_new}")
                        downloaded += len(truly_new)
                    files_before = set(os.listdir(download_dir))
                else:
                    print(f"[download] \u2717 No new file detected.")
                    ss(driver, f"result_{idx+1}_no_file")

                # Dismiss any remaining dialogs before next iteration
                dismiss_dialogs(driver)
                time.sleep(1)
            else:
                print(f"[download] \u2717 Download button not found for result {idx+1}")
                dump_toolbar_buttons(driver)
                ss(driver, f"result_{idx+1}_no_dl_btn")

        except Exception as e:
            print(f"[download] Error on result {idx+1}: {e}")
            traceback.print_exc()
            ss(driver, f"result_{idx+1}_error")

    # Save updated manifest
    save_manifest(download_dir, manifest)

    if skipped:
        print(f"[download] Skipped {skipped} file(s) already downloaded.")
    return downloaded


def dismiss_dialogs(driver):
    """Dismiss any modal dialogs that might be blocking interaction."""
    try:
        # Check for MUI Dialog overlay
        dialogs = driver.find_elements(By.CSS_SELECTOR, "div.MuiDialog-container")
        for dialog in dialogs:
            if dialog.is_displayed():
                # Try pressing Escape to close
                ActionChains(driver).send_keys(Keys.ESCAPE).perform()
                time.sleep(1)
                return True
    except Exception:
        pass
    return False


def handle_download_confirmation(driver):
    """Handle the 'Download Confirmation' dialog that appears after clicking download."""
    try:
        # Wait briefly for the dialog to appear
        dialog_btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable(
                (By.XPATH, "//div[contains(@class,'MuiDialog')]//button[contains(text(),'Download')]")
            )
        )
        print("[download] Confirmation dialog appeared, clicking 'Download'...")
        dialog_btn.click()
        time.sleep(2)
        return True
    except Exception:
        # Maybe no confirmation dialog this time
        return False


def find_download_button(driver):
    """Find the download button in the document viewer toolbar."""
    # Primary: aria-label='Download'
    selectors = [
        (By.XPATH, "//button[@aria-label='Download']"),
        (By.CSS_SELECTOR, "[data-testid='FileDownloadOutlinedIcon']"),
        (By.CSS_SELECTOR, "[data-testid='ExportToPDFButtonWrapper']"),
        (By.XPATH, "//button[contains(@aria-label,'Download')]"),
        (By.XPATH, "//button[contains(@aria-label,'download')]"),
    ]
    for by, sel in selectors:
        try:
            for el in driver.find_elements(by, sel):
                if el.is_displayed():
                    # If it's an SVG icon, click its parent button
                    tag = el.tag_name.lower()
                    if tag in ("svg", "path", "div") and tag != "button":
                        # Try to find the parent button
                        try:
                            parent_btn = el.find_element(By.XPATH, "./ancestor::button")
                            if parent_btn.is_displayed():
                                return parent_btn
                        except Exception:
                            return el
                    return el
        except Exception:
            pass

    # Fallback: scan all buttons
    for btn in driver.find_elements(By.TAG_NAME, "button"):
        try:
            if not btn.is_displayed():
                continue
            aria = (btn.get_attribute("aria-label") or "").lower()
            title = (btn.get_attribute("title") or "").lower()
            inner = (btn.get_attribute("innerHTML") or "").lower()
            if any(kw in f"{aria} {title}" for kw in ["download", "export"]):
                return btn
            if "filedownload" in inner or "FileDownload" in (btn.get_attribute("innerHTML") or ""):
                return btn
        except Exception:
            pass
    return None


def dump_toolbar_buttons(driver):
    """Debug: print all visible buttons."""
    print("  [debug] Visible buttons:")
    for i, btn in enumerate(driver.find_elements(By.TAG_NAME, "button")):
        try:
            if btn.is_displayed():
                aria = btn.get_attribute("aria-label") or ""
                title = btn.get_attribute("title") or ""
                txt = btn.text.strip().replace('\n', ' ')[:40]
                testid = btn.get_attribute("data-testid") or ""
                if aria or title or txt or testid:
                    print(f"    btn[{i}]: text='{txt}', aria='{aria}', title='{title}', testid='{testid}'")
        except Exception:
            pass


def main():
    parser = argparse.ArgumentParser(
        description="AlphaSense Search & Download Skill - search and download documents from AlphaSense."
    )
    parser.add_argument("keyword", help="Search keyword (e.g. '百度', 'Tesla', '推特')")
    parser.add_argument("-n", "--count", type=int, default=10, help="Number of results to download (default: 10)")
    args = parser.parse_args()

    search_keyword = args.keyword
    download_count = args.count

    if not EMAIL or not PASSWORD:
        print("[error] ALPHA_SENSE_EMAIL and ALPHA_SENSE_PASSWORD must be set in .env or environment.")
        print("[error] See SKILL.md for configuration instructions.")
        sys.exit(1)

    ensure_dirs()

    keyword_dir = os.path.join(OUTPUT_DIR, search_keyword)
    os.makedirs(keyword_dir, exist_ok=True)
    print(f"[main] Search keyword: {search_keyword}")
    print(f"[main] Download count: {download_count}")
    print(f"[main] Download directory: {keyword_dir}")

    driver = create_driver(keyword_dir)

    try:
        # Step 1: Check if already logged in (persistent chrome profile)
        if not is_logged_in(driver):
            if not do_login(driver):
                print("[main] Login failed, aborting.")
                sys.exit(1)

        # Step 2: Wait for SPA to fully render
        wait_for_spa(driver)

        # Step 3: Click "New Thread"
        click_new_thread(driver)
        time.sleep(2)

        # Step 4: Enter search keyword and send
        if not send_search_query(driver, search_keyword):
            print("[main] Could not enter search query, aborting.")
            sys.exit(1)

        # Step 5: Wait for results
        if not wait_for_results(driver):
            print("[main] Results did not load in time, aborting.")
            sys.exit(1)

        # Step 6: Download results
        downloaded = download_results(driver, keyword_dir, download_count)
        print(f"\n{'='*60}")
        print(f"[main] Downloaded {downloaded} new file(s) this run.")
        print(f"[main] Files saved in: {keyword_dir}")

        # List downloaded files (exclude manifest)
        for f in sorted(os.listdir(keyword_dir)):
            if f.startswith("."):
                continue
            fpath = os.path.join(keyword_dir, f)
            size = os.path.getsize(fpath)
            print(f"  {f} ({size:,} bytes)")
        print(f"{'='*60}")

    except Exception as e:
        print(f"[main] Exception: {e}")
        traceback.print_exc()
        ss(driver, "exception")
        sys.exit(1)
    finally:
        driver.quit()
        print("\n[main] Browser closed.")


if __name__ == "__main__":
    main()
